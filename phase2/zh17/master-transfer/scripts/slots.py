"""Map real destination placeholder rectangles without distorting pictures."""
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from math import ceil
import deck as D

def need(ok,msg):
    if not ok:raise ValueError(msg)
def rects(template,wanted,count):
    need(wanted is None or type(wanted) in (str,int),'Use a layout name or integer index')
    if isinstance(wanted,str):
        need(sum(l.name==wanted for l in D.layouts(template))<=1,'Duplicate layout names; choose a numeric index')
    candidates=[]
    for i,l in enumerate(D.layouts(template)):
        if wanted is not None and wanted not in (l.name,i):continue
        # Automatic placement assumes horizontal text. Honor explicit vertical layouts.
        if wanted is None and any(x._element.xpath('.//p:ph[@orient="vert"]|.//a:bodyPr[@vert and @vert!="horz"]')
                                  for x in l.placeholders if x.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.TITLE,PH.CENTER_TITLE)):continue
        title=[x for x in l.placeholders if x.placeholder_format.type in (PH.TITLE,PH.CENTER_TITLE)]
        bodies=[x for x in l.placeholders if x.placeholder_format.type in (PH.OBJECT,PH.BODY,PH.SUBTITLE) and x.width and x.height]
        if len(title)!=1 or len(bodies)<count:continue
        bodies.sort(key=lambda x:(x.left,x.top))
        if count==1:bodies.sort(key=lambda x:-(x.width*x.height))
        # A cover layout carries a subtitle instead of a content body; keep it reachable by name.
        kind=0 if any(x.placeholder_format.type in (PH.OBJECT,PH.BODY) for x in bodies) else 1
        candidates.append((kind if wanted is None else 0,len(bodies)-count,-sum(z.width*z.height for z in bodies[:count]),i,title[0],bodies[:count]))
    need(candidates,'No matching title/content slots. Select another layout or map explicitly.')
    _,_,_,i,title,slots=min(candidates,key=lambda c:c[:4])
    return i,title,slots
def mapping(src,tpl,a,plan,log):
    plan.update(mode='adapt',template=a['template'],split_chart=False)
    w,h=tpl.slide_width,tpl.slide_height
    log['mapping']=[]
    for n,s in enumerate(src.slides,1):
        title=s.shapes.title
        bodies=[x for x in s.placeholders if x.has_text_frame and x.text.strip() and x.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.SUBTITLE)]
        media=[x for x in s.shapes if x.has_chart or x.has_table or hasattr(x,'image')]
        wanted=a.get('layouts',{}).get(str(n),a.get('layout'))
        needed=max(1,len(bodies))
        if isinstance(wanted,str) and not a.get('strict'):
            norm=lambda x:' '.join(x.split()).casefold()
            matches=[l.name for l in D.layouts(tpl) if norm(l.name)==norm(wanted)]
            if len(matches)==1 and wanted!=matches[0]:
                log['repairs'].append(['layout name',n,wanted,matches[0]]);wanted=matches[0]
            elif not matches and wanted.strip().isdecimal():
                log['repairs'].append(['layout id',n,wanted,int(wanted)]);wanted=int(wanted)
        try:
            try:idx,heading,targets=rects(tpl,wanted,needed)
            except ValueError as conflict:
                if a.get('strict') or wanted is None:raise
                idx,heading,targets=rects(tpl,None,needed)
                log['pending'].append(dict(page=n,requested=wanted,draft=D.layouts(tpl)[idx].name,draft_index=idx,reason=str(conflict),action=f'请核对第 {n} 页候选版式，确认后在 layouts 中指定索引 {idx}'))

            if n==1:plan['layout']=idx
            change=dict(layout=idx,slots={},boxes={},textboxes={},points={})
            if title is not None and title.text.strip():change['slots'][str(title.shape_id)]=D.ph(heading)
            if len(bodies)>1 and media:raise ValueError('Multiple text columns plus media require detailed mapping on slide '+str(n))
            for x,y in zip(bodies,targets):change['slots'][str(x.shape_id)]=D.ph(y)
            slot=targets[0]
            u,v,b,c=[t/z for t,z in zip(D.box(slot),(w,h,w,h))]
            need(min(u,v)>=0 and max(u+b,v+c)<=1.0001 and min(b,c)>0,'Invalid content area in template')
            # Preserve peripheral content in target header/footer space rather than letterboxing it into the body.
            for obj in s.shapes:
                if obj.is_placeholder or obj.has_chart or obj.has_table or hasattr(obj,'image'):continue
                x0,y0,ww,hh=[z/q for z,q in zip(D.box(obj),(src.slide_width,src.slide_height)*2)]
                if obj.has_text_frame and obj.text.strip() and y0>=.9 and hh<=.10:
                    margin=1-v-c
                    if margin<hh+.01:
                        need(not a.get('strict') and len(bodies)<=1 and v+hh+.01<.75,'Footer needs an explicit slot')
                        c=1-v-hh-.012
                        if bodies:change['textboxes'][str(bodies[0].shape_id)]=[u,v,b,c]
                        margin=1-v-c
                        log['repairs'].append(['reserved footer space',n,round(margin,4)])
                    change['boxes'][str(obj.shape_id)]=[u,v+c+(margin-hh)/2,b,hh]
                elif hh<.012 and ww>.5 and y0<.35:
                    edge=(heading.top+heading.height)/h
                    need(v-edge>=hh,'Header separator does not fit')
                    change['boxes'][str(obj.shape_id)]=[u,(edge+v-hh)/2,b,hh]
            if media:
                if bodies:
                    text=bodies[0];f=min(.51,.415+D.words(text.text)/750)
                    txtw=b*f;gap=b*.045
                    change['textboxes'][str(text.shape_id)]=[u,v,txtw,c]
                    u+=txtw+gap;b-=txtw+gap
                need(len(media)<=4,'Map more than four visuals explicitly')
                # Stacked visuals suit a narrow column; two columns suit an unoccupied wide body.
                cols=2 if len(media)>2 or (len(media)==2 and b*w>c*h*1.35) else 1
                rows=ceil(len(media)/cols)
                width=(b-(cols-1)*.024)/cols;height=(c-(rows-1)*.026)/rows
                for j,x in enumerate(media):
                    need(not getattr(x,'rotation',0),'Rotated media require manual mapping')
                    key=str(x.shape_id)
                    change['boxes'][key]=[u+(j%cols)*(width+.024),v+(j//cols)*(height+.026),width,height]
            for x,y in zip(bodies,targets):
                key=str(x.shape_id)
                width,height=change['textboxes'].get(key,[None,None,y.width/w,y.height/h])[2:]
                lines=x.text.splitlines()
                size=next((z for z in range(23,15,-1) if sum(max(1,ceil(D.words(t)*z/max(1,width*w/12700-44))) for t in lines)*z*1.42+12<=height*h/12700),None)
                need(size,'Choose a roomier layout for text on page '+str(n))
                change['points'][key]=min(size,21 if media else 23)
            plan['changes'][str(n)]=change
            log['mapping'].append(dict(page=n,layout_name=D.layouts(tpl)[idx].name,**change))
        except ValueError as exc:
            if a.get('strict'): raise
            log['pending'].append(dict(page=n,reason=str(exc),action='该页改用自动版式或人工映射后重跑'))
            continue
