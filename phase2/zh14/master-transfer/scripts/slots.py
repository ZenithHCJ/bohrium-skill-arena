"""Map real destination placeholder rectangles without distorting pictures."""
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from math import ceil
import deck as D

def need(ok,msg):
    if not ok:raise ValueError(msg)
def rects(template,wanted,count):
    candidates=[]
    for i,l in enumerate(D.layouts(template)):
        if wanted is not None and wanted not in (l.name,i):continue
        title=[x for x in l.placeholders if x.placeholder_format.type in (PH.TITLE,PH.CENTER_TITLE)]
        bodies=[x for x in l.placeholders if x.placeholder_format.type in (PH.OBJECT,PH.BODY) and x.width and x.height]
        if len(title)!=1 or len(bodies)<count:continue
        bodies.sort(key=lambda x:(x.left,x.top))
        if count==1:bodies.sort(key=lambda x:-(x.width*x.height))
        candidates.append((len(bodies)-count,-sum(z.width*z.height for z in bodies[:count]),i,title[0],bodies[:count]))
    need(candidates,'No matching title/content slots. Select another layout or map explicitly.')
    _,_,i,title,slots=min(candidates,key=lambda c:c[:3])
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
        idx,heading,targets=rects(tpl,wanted,max(1,len(bodies)))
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
                need(margin>=hh+.01,'Footer needs an explicit slot')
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
def table_grid(shape,coords):
    # The table grid and the enclosing graphic frame each record their own dimensions.
    for items,attr,target in [(shape.table.rows,'height',coords[3]),(shape.table.columns,'width',coords[2])]:
        old=[getattr(x,attr) for x in items]
        need(sum(old)>0,'Empty source grid')
        remain=target
        for j,x in enumerate(items):
            val=remain if j==len(old)-1 else round(target*old[j]/sum(old))
            need(val>0,'Insufficient space for table')
            setattr(x,attr,val);remain-=val

