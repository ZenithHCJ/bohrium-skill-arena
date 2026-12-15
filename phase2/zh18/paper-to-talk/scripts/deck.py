"""Editable slide builder and bounded editor. Paths relative to the plan."""
import sys,json,os,hashlib,shutil,tempfile,subprocess,re,unicodedata,math
from pathlib import Path
from copy import deepcopy
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.enum.chart import XL_CHART_TYPE
from pptx.chart.data import CategoryChartData
from PIL import Image
import pptx
from pptx.oxml.ns import qn

def check(ok,msg):
    if not ok: raise ValueError(msg)
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,obj): Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def layouts(pr): return [l for m in pr.slide_masters for l in m.slide_layouts]
def box(s): return [s.left,s.top,s.width,s.height]
def ph(s): return s.placeholder_format.idx if s.is_placeholder else None
def inspect(pr):
    return dict(size=[pr.slide_width,pr.slide_height],layouts=[dict(index=i,name=l.name,master=str(l.slide_master.part.partname),
        slots=[[ph(s),str(s.placeholder_format.type),box(s)] for s in l.placeholders]) for i,l in enumerate(layouts(pr))],
        slides=[dict(page=i,layout=s.slide_layout.name,items=[[x.shape_id,x.name,ph(x),x.text if x.has_text_frame else str(x.shape_type),box(x)] for x in s.shapes]) for i,s in enumerate(pr.slides,1)])
def load(path):
    if not path:
        return Presentation()
    return Presentation(path)
def remove(x): x._element.getparent().remove(x._element)
def fresh(template):
    pr=load(template)
    if not template:
        from dimensions import wide
        wide(pr)
    for item in list(pr.slides._sldIdLst):
        pr.part.drop_rel(item.rId)
        pr.slides._sldIdLst.remove(item)
    return pr
def words(s):
    return sum(1 if unicodedata.east_asian_width(c) in 'WF' else .55 for c in s)
def fit(x,t,size,minimum):
    w,h=x.width/12700-16,x.height/12700-9
    for n in range(size,minimum-1,-1):
        if sum(max(1,math.ceil(words(a)*n/max(1,w))) for a in t.splitlines())*n*1.42<=h: return n
    raise ValueError('Text exceeds slot. Shorten or choose a wider layout: '+t[:70])
def trim(x,t,minimum):
    """Keep the slot readable: drop whole lines, then characters, and report the remainder."""
    lines=t.splitlines()
    while len(lines)>1:
        lines.pop()
        s='\n'.join(lines)
        try: return fit(x,s,minimum,minimum),s,t[len(s):].lstrip('\n')
        except ValueError: pass
    s=lines[0] if lines else ''
    while s:
        try: return fit(x,s,minimum,minimum),s,t[len(s):]
        except ValueError: s=s[:-1]
    return minimum,'',t
def fill(x,t,size=23,minimum=17):
    check(t.strip(),'empty text')
    try: n,used,dropped=fit(x,t,size,minimum),t,''
    except ValueError: n,used,dropped=trim(x,t,minimum)
    f=x.text_frame
    f.word_wrap=True
    f.auto_size=MSO_AUTO_SIZE.NONE
    f.text=used
    for p in f.paragraphs: p.font.size=Pt(n)
    return dropped
def source_footers(pr,plan):
    """Add native text only to available space on new slides, after layout repair."""
    from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
    total=len(pr.slides)
    width,height=pr.slide_width,pr.slide_height
    margin=int(width*.052)
    numwidth=max(Pt(54),int(width*.09))
    measure=width-2*margin-numwidth-Pt(12)
    h=Pt(21)
    bottom=height-max(Pt(8),int(.024*height))
    def available(s,y):
        for group in (s,s.slide_layout,s.slide_layout.slide_master):
            for o in group.shapes:
                if group is not s and o.is_placeholder: continue
                if any(v is None for v in (o.left,o.top,o.width,o.height)):return False
                if o.left+o.width<=margin or o.left>=width-margin:continue
                if o.top+o.height+Pt(3)>y and o.top-Pt(3)<y+h:return False
        return True
    plan['footers']=[]
    for i,s in enumerate(pr.slides,1):
        src=' '.join(plan['pages'][i-1].get('source','').split())
        tag=f'{i} / {total}'
        font=next((n for n in [12,11,10] if Pt(n*words(src)*1.1)<measure and Pt(n*words(tag)*1.1)<numwidth),None)
        y=next((bottom-h-Pt(k) for k in [0,5,10,15,20,25] if bottom-h-Pt(k)>=height*.865 and available(s,bottom-h-Pt(k))),None)
        if not src or font is None or y is None:
            plan['page_pending'].append(dict(page=i,reason='页脚无安全空间或来源过长，详见备注。',action='请核对版式，提供准确短引或手动安排出处与页码。'))
            continue
        entry={'page':i}
        for name,txt,x,w,align in [('source',src,margin,measure,PP_ALIGN.LEFT),('folio',tag,width-margin-numwidth,numwidth,PP_ALIGN.RIGHT)]:
            obj=s.shapes.add_textbox(x,y,w,h)
            obj.name='Reference '+name
            t=obj.text_frame
            t.clear()
            t.margin_top=t.margin_bottom=t.margin_left=t.margin_right=0
            t.auto_size=MSO_AUTO_SIZE.NONE
            t.word_wrap=False
            t.vertical_anchor=MSO_ANCHOR.MIDDLE
            p=t.paragraphs[0]
            p.alignment=align
            p.space_before=p.space_after=Pt(0)
            r=p.add_run();r.text=txt;r.font.size=Pt(font)
            entry[name]=[obj.shape_id,txt]
        plan['footers'].append(entry)


def present(pr,a):
    l=layouts(pr)[a.get('layout',1)]
    s=pr.slides.add_slide(l)
    title=s.placeholders[a['title_slot']] if 'title_slot' in a else s.shapes.title
    check(title is not None,'choose title_slot')
    over=fill(title,a['title'],a.get('title_pt',32),a.get('min_title',22))
    body=[x for x in s.placeholders if ph(x)!=ph(title) and x.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.SUBTITLE,PH.PICTURE)]
    if 'slot' in a: x=s.placeholders[a['slot']]
    elif body: x=body[0]
    else:
        # Cover layouts carry a title and subtitle only; keep the layout and add a body box.
        top=title.top+title.height
        x=s.shapes.add_textbox(title.left,top,title.width,max(Emu(91440),pr.slide_height-top-Emu(91440)))
    check(ph(x)!=ph(title),'body equals title')
    X,Y,W,H=box(x)
    media=[k for k in ('image','chart','table') if k in a]
    check(len(media)<=1,'one main visual per page')
    if media:
        if 'visual_slot' in a:
            y=s.placeholders[a['visual_slot']]
            check(ph(y) not in (ph(x),ph(title)),'visual slot reused')
            X,Y,W,H=box(y)
            remove(y)
        else:
            fraction=.38 if 'image' in a else .40
            x.left,x.top,x.width,x.height=X,Y,int(W*fraction),H
            X+=int(W*(fraction+.035))
            W=int(W*(.965-fraction))
        if 'image' in a:
            with Image.open(a['image']) as im: w,h=im.size
            r=min(W/w,H/h)
            obj=s.shapes.add_picture(a['image'],int(X+(W-r*w)/2),int(Y+(H-r*h)/2),int(r*w),int(r*h))
        elif 'chart' in a:
            c=a['chart']
            check(c['unit'].strip() and c['labels'] and all(len(v)==len(c['labels']) for v in c['series'].values()) and c['series'],'series, units or labels')
            d=CategoryChartData()
            d.categories=c['labels']
            for name,v in c['series'].items():
                check(all(type(z) in (float,int) and math.isfinite(z) for z in v),'invalid measurement')
                d.add_series(name+' ('+c['unit']+')',v)
            obj=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,X,Y,W,H,d)
            obj.chart.has_legend=len(c['series'])>1
            if obj.chart.has_legend:
                from pptx.enum.chart import XL_LEGEND_POSITION
                obj.chart.legend.position=XL_LEGEND_POSITION.BOTTOM
                obj.chart.legend.include_in_layout=True
            obj.chart.has_title=True
            obj.chart.chart_title.text_frame.text=c.get('title',next(iter(c['series'])) if len(c['series'])==1 else 'Comparison')+' ('+c['unit']+')'
            if min(v for vals in c['series'].values() for v in vals)>=0: obj.chart.value_axis.minimum_scale=0
            if min(v for vals in c['series'].values() for v in vals)<0 and max(v for vals in c['series'].values() for v in vals)<=0: obj.chart.value_axis.maximum_scale=0
            obj.chart.plots[0].has_data_labels=True
        else:
            rows=a['table']
            check(all(len(r)==len(rows[0]) for r in rows),'ragged table')
            obj=s.shapes.add_table(len(rows),len(rows[0]),X,Y,W,H)
            for i,row in enumerate(rows):
                for j,v in enumerate(row): obj.table.cell(i,j).text=str(v)
        obj.name=a.get('caption',media[0])
    over+=fill(x,'\n'.join(a['body']+([a['caption']] if a.get('caption') else [])),a.get('pt',22),a.get('min_pt',16))
    if over:a['overflow']=over
    if a.get('emphasis',True) and any(re.search(r'[\u3400-\u9fff]',t) for t in a['body']):
        paras=x.text_frame.paragraphs
        for j,p in enumerate(paras):
            n=int(p.font.size.pt)
            if not media and len(paras)<=4:
                p.space_after=Pt(17)
                if j==0:
                    p.font.bold=True
                    if words(p.text)*(n+4)<x.width/12700-54:p.font.size=Pt(n+4)
            elif media:
                usable=x.width/12700-52
                # Avoid isolated CJK characters and separated equation labels.
                if usable>0:
                    cost=words(p.text)
                    for size in range(n,a.get('min_pt',16)-1,-1):
                        lines=math.ceil(cost*size/usable)
                        if lines<=1 or cost-(lines-1)*usable/size>=4:
                            p.font.size=Pt(size)
                            break
    return s

def repair(s,pr,a,mode,page,log):
    # Only modify newly created objects or mapped destination placeholders.
    if mode=='edit':return
    for x in s.shapes:
        if not (x.is_placeholder and x.has_text_frame and x.text.strip()):continue
        box0=box(x)
        if any(v is None or v<=0 for v in box0[2:]):
            dest=s.slide_layout.placeholders.get(ph(x))
            check(dest is not None and all(v and v>0 for v in box(dest)[2:]),'invalid master placeholder')
            x.left,x.top,x.width,x.height=box(dest)
            log.append([page,x.shape_id,'restored layout box',box0,box(x)])
        if mode!='new' or (s.shapes.title is not None and ph(x)==ph(s.shapes.title)):continue
        frame=x.text_frame
        paras=frame.paragraphs
        gap=0
        if 1<len(paras)<=4:
            # Use the available vertical space without scaling below the requested floor.
            sizes=[p.font.size.pt if p.font.size else a.get('pt',22) for p in paras]
            h=x.height/12700-18
            usable=max(1,x.width/12700-50)
            def height():
                return sum(max(1,math.ceil(words(p.text)*n/usable))*n*1.48 for p,n in zip(paras,sizes))
            while height()>h and max(sizes)>a.get('min_pt',16):
                sizes[sizes.index(max(sizes))]-=1
            check(height()<=h,'shorten text; no room within type floor')
            gap=min(28,max(0,(h-height())/(len(paras)+1)))
            for j,(p,n) in enumerate(zip(paras,sizes)):
                p.font.size=Pt(n)
                p.space_after=Pt(gap if j<len(paras)-1 else 0)
            from pptx.enum.text import MSO_ANCHOR
            frame.vertical_anchor=MSO_ANCHOR.MIDDLE
            log.append([page,x.shape_id,'balanced lines',sizes,round(gap,1)])

def edit(s,a):
    for e in a.get('edits',[]):
        x=next(z for z in s.shapes if z.shape_id==e['id'])
        if 'image' in e:
            check(digest_bytes(x.image.blob)==e['before_sha256'],'old image changed')
            with Image.open(e['image']) as im:
                check(abs(im.width/im.height-x.image.size[0]/x.image.size[1])<.001,'image ratio changed')
            _,rid=s.part.get_or_add_image_part(e['image'])
            x._element.blipFill.blip.set(qn('r:embed'),rid)
            continue
        target=x.table.cell(*e['cell']) if 'cell' in e else x
        if 'paragraphs' in e:
            check(target.text==e['old'] and len(target.text_frame.paragraphs)==1 and len(target.text_frame.paragraphs[0].runs)==1,'need exact plain single-run body')
            check(e['paragraphs'] and all(isinstance(v,str) and v.strip() for v in e['paragraphs']),'empty paragraph')
            frame=target.text_frame
            p=frame.paragraphs[0]
            p.runs[0].text=e['paragraphs'][0]
            for item in e['paragraphs'][1:]:
                clone=deepcopy(p._p)
                clone.find(qn('a:r')).find(qn('a:t')).text=item
                frame._txBody.append(clone)
            continue
        check(e['old'] and target.text.count(e['old'])==1,'stale or ambiguous text')
        if e.get('span'):
            from lxml import etree
            paras=[p for p in target.text_frame.paragraphs if e['old'] in p.text]
            check(len(paras)==1,'do not cross paragraphs')
            para=paras[0]
            check(''.join(r.text for r in para.runs)==para.text,'field or break in text')
            first=para.text.index(e['old'])
            last=first+len(e['old'])
            at=0
            affected=[]
            for run in para.runs:
                end=at+len(run.text)
                if end>first and at<last and run.text:affected.append((run,at))
                at=end
            def style(run):
                props=run._r.find(qn('a:rPr'))
                return etree.tostring(props,method='c14n') if props is not None else b''
            check(len({style(r) for r,_ in affected})==1,'mixed run style; split edit')
            for j,(r,offset) in enumerate(affected):
                r.text=r.text[:max(0,first-offset)]+(e['new'] if j==0 else '')+r.text[last-offset:]
            continue
        matches=[r for p in target.text_frame.paragraphs for r in p.runs if e['old'] in r.text]
        check(len(matches)==1,'match must be inside a single run')
        matches[0].text=matches[0].text.replace(e['old'],e['new'])
def digest_bytes(b): return hashlib.sha256(b).hexdigest()

def migrate(pr,src,s,a):
    dest=pr.slides.add_slide(layouts(pr)[a['layout']])
    used=set()
    scale=min(pr.slide_width/src.slide_width,pr.slide_height/src.slide_height)
    for x in s.shapes:
        key=str(x.shape_id)
        if key in a.get('slots',{}) or x.is_placeholder and x.has_text_frame:
            if not x.text.strip(): continue
            idx=a.get('slots',{}).get(key,ph(x))
            check(idx not in used,'duplicate destination slot')
            used.add(idx)
            y=dest.placeholders[idx]
            check(y.has_text_frame and x.has_text_frame,'non-text slot')
            f=y.text_frame
            f.clear()
            for j,p in enumerate(x.text_frame.paragraphs):
                q=f.add_paragraph() if j else f.paragraphs[0]
                q.level=p.level
                for run in p.runs:
                    check(not run.hyperlink.address,'map links manually')
                    r=q.add_run()
                    r.text=run.text
                    r.font.bold=run.font.bold
                    r.font.italic=run.font.italic
            check(y.text==x.text,'rich text or field loss; migrate manually')
            if key in a.get('textboxes',{}):
                u,v,w,h=a['textboxes'][key]
                y.left,y.top,y.width,y.height=int(u*pr.slide_width),int(v*pr.slide_height),int(w*pr.slide_width),int(h*pr.slide_height)
            if key in a.get('points',{}):
                for p in f.paragraphs: p.font.size=Pt(a['points'][key])
            continue
        check(not x.is_placeholder or hasattr(x,'image'),'map non-text placeholder manually')
        coords=[int(k*scale) for k in box(x)]
        coords[0]+=int((pr.slide_width-src.slide_width*scale)/2)
        coords[1]+=int((pr.slide_height-src.slide_height*scale)/2)
        if key in a.get('boxes',{}):
            coords=[int(v*m) for v,m in zip(a['boxes'][key],[pr.slide_width,pr.slide_height]*2)]
            check(len(coords)==4 and coords[2]>0 and coords[3]>0,'invalid target rectangle')
            if hasattr(x,'image'):
                u,v,w,h=coords
                k=min(w/x.width,h/x.height)
                coords=[int(u+(w-x.width*k)/2),int(v+(h-x.height*k)/2),int(x.width*k),int(x.height*k)]
        el=deepcopy(x._element)
        for node in el.iter():
            for k,v in list(node.attrib.items()):
                if k.startswith('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'):
                    rel=s.part.rels[v]
                    if k==qn('r:id') and rel.reltype.endswith('/chart') and not rel.is_external:
                        from pptx.parts.chart import ChartPart
                        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
                        part=rel.target_part
                        check(len(part.rels)==1 and all(not r.is_external and r.reltype==RT.PACKAGE for r in part.rels.values()),'external or styled chart needs manual migration')
                        pack=dest.part.package
                        new=ChartPart.load(pack.next_partname(ChartPart.partname_template),part.content_type,pack,part.blob)
                        book=part.chart_workbook.xlsx_part
                        check(book is not None and str(book.partname).endswith('.xlsx'),'unsupported workbook')
                        for ext in list(new._element.iter(qn('c:externalData'))):ext.getparent().remove(ext)
                        new.chart_workbook.update_from_xlsx_blob(book.blob)
                        node.set(k,dest.part.relate_to(new,RT.CHART))
                        continue
                    check(k==qn('r:embed') and rel.reltype.endswith('/image'),'unsupported link, media or embedded object')
                    import io
                    node.set(k,dest.part.get_or_add_image_part(io.BytesIO(rel.target_part.blob))[1])
        for tag in el.iter(qn('p:ph')): tag.getparent().remove(tag)
        ids=list(el.iter(qn('p:cNvPr')))
        check(len(ids)==1 and el.tag not in (qn('p:cxnSp'),qn('p:grpSp')),'connected or grouped object requires native migration')
        ids[0].set('id',str(dest.shapes._next_shape_id))
        dest.shapes._spTree.insert_element_before(el,'p:extLst')
        y=dest.shapes[-1]
        y.left,y.top,y.width,y.height=coords
    if s.has_notes_slide:
        dest.notes_slide.notes_text_frame.text=s.notes_slide.notes_text_frame.text
    return dest
def prepare(plan):
    pages=plan['pages']
    check(len(pages)==plan['count']>0,'page count')
    for a in pages:
        for k in ('role','source','claim'): check(a[k].strip(),k)
    if 'seconds' in plan:
        total=plan['seconds']-plan.get('reserve',0)
        weights=[a.get('weight',1) for a in pages]
        check(min(weights)>0 and total>=len(pages) and plan.get('reserve',0)>=0,'time budget')
        used=0
        for i,a in enumerate(pages):
            end=i+1+round((total-len(pages))*sum(weights[:i+1])/sum(weights))
            a['start'],a['duration']=used,end-used
            used=end
    if plan.get('audience') and not plan.get('no_qa'):
        check(plan.get('goal') and plan.get('seconds') and any(p.get('qa') for p in pages),'goal, time and audience questions required')
    return pages
def render(p):
    office=shutil.which('soffice') or shutil.which('libreoffice')
    if not office: return 'No LibreOffice. Export independently and verify before delivery.'
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([office,'-env:UserInstallation='+Path(t).as_uri(),'--headless','--convert-to','pdf','--outdir',str(p.parent),str(p)],check=True,timeout=120)
    check(p.with_suffix('.pdf').is_file(),'PDF missing')
    return 'PDF exported. Inspect each page.'
def drop(pr,n):
    while len(pr.slides._sldIdLst)>n:
        item=pr.slides._sldIdLst[-1]
        pr.part.drop_rel(item.rId)
        pr.slides._sldIdLst.remove(item)
def snapshot(s):
    return deepcopy(s._element)
def restore(s,snap):
    el=s._element
    for k in list(el.attrib): del el.attrib[k]
    for k,v in snap.attrib.items(): el.set(k,v)
    for c in list(el): el.remove(c)
    for c in list(snap): el.append(deepcopy(c))
def fallback(pr,a,mode,src,i,pending):
    """Preserve page count and source text; one page must not discard the deck."""
    if mode=='edit': return src.slides[i]
    spec=dict(a)
    for k in ('crop','image','chart','table','visual_slot','boxes','textboxes'): spec.pop(k,None)
    spec['title']=str(a.get('title') or a.get('claim') or '')
    spec['body']=[spec['title']]
    spec['min_title']=14; spec['min_pt']=14
    try: return present(pr,spec)
    except Exception as exc:
        pending.append(dict(page=i+1,reason='备用页仍失败：'+str(exc),action='人工排该页后重跑'))
        ls=layouts(pr)
        return pr.slides.add_slide(ls[min(a.get('layout',1),len(ls)-1)])
def build(plan,out):
    if plan.get('mode') in ('edit','adapt') and 'pages' not in plan:
        original=load(plan['input'])
        plan['pages']=[]
        for i,s in enumerate(original.slides,1):
            row=dict(role="source slide",claim=s.shapes.title.text if s.shapes.title else "source slide "+str(i),source=plan['input']+" p"+str(i),layout=plan.get('layout',1))
            row.update(plan.get('changes',{}).get(str(i),{}))
            plan['pages'].append(row)
        if any(str(int(n))!=n or not 1<=int(n)<=len(original.slides) for n in plan.get('changes',{})):raise ValueError("page not found")
    if 'changes' in plan and plan.get('mode') not in ('adapt','edit'):
        raise ValueError('select edit or adapt')
    pages=prepare(plan)
    mode=plan.get('mode','new')
    check(mode in ('new','edit','adapt'),'mode')
    src=load(plan['input']) if mode!='new' else None
    if src: check(len(src.slides)==len(pages),'one record per existing page')
    if mode=='adapt': check(plan.get('template'),'target template required')
    if mode=='edit': check(not plan.get('template'),'edit uses existing master, adapt separately')
    pr=src if mode=='edit' else fresh(plan.get('template'))
    before=inspect(src)['slides'] if src else []
    pending=[]
    for i,a in enumerate(pages):
        keep=len(pr.slides._sldIdLst)
        snap=snapshot(src.slides[i]) if mode=='edit' else None
        try:
            if mode=='new':
                if 'crop' in a:
                    import pymupdf as pdf,io
                    cp=a['crop']
                    check('image' not in a and a.get('caption'),'supply one crop and its caption')
                    with pdf.open(cp['file']) as doc:
                        check(type(cp['page'])==int and 1<=cp['page']<=len(doc),'physical page out of range')
                        pg=doc[cp['page']-1]
                        r=pdf.Rect(cp['rect'])
                        check(pg.rotation==0 and pg.rect.contains(r) and not r.is_empty,'invalid rectangle or rotated PDF')
                        pix=pg.get_pixmap(clip=r,matrix=pdf.Matrix(3,3))
                        check(not pix.is_unicolor,'blank figure crop: verify PDF page and rectangle')
                        img=pix.tobytes('png')
                        cp['source_sha256']=digest(cp['file'])
                        cp['crop_sha256']=digest_bytes(img)
                        spec=dict(a,image=io.BytesIO(img))
                        s=present(pr,spec)
                        if spec.get('overflow'):a['overflow']=spec['overflow']
                else:s=present(pr,a)
            elif mode=='edit':
                s=src.slides[i]
                edit(s,a)
            else:
                old=src.slides[i]
                if plan.get('split_chart') and any(x.has_chart for x in old.shapes):
                    charts=[x for x in old.shapes if x.has_chart]
                    bodies=[x for x in old.placeholders if x.has_text_frame and x.text.strip() and (old.shapes.title is None or ph(x)!=ph(old.shapes.title))]
                    check(len(charts)==len(bodies)==1,'split_chart expects one chart and one body')
                    a.setdefault('boxes',{}).setdefault(str(charts[0].shape_id),[.46,.245,.49,.63])
                    a.setdefault('textboxes',{}).setdefault(str(bodies[0].shape_id),[.055,.245,.36,.63])
                s=migrate(pr,src,old,a)
            if plan.get('repairs') is not None:
                repair(s,pr,a,mode,i+1,plan['repairs'])
        except Exception as exc:
            drop(pr,keep)
            if snap is not None: restore(src.slides[i],snap)
            pending.append(dict(page=i+1,reason=type(exc).__name__+' '+str(exc),action='核对原始材料与版式后重跑该页'))
            s=fallback(pr,a,mode,src,i,pending)
        note=a.get('notes','')
        if note:
            note+='\n'+a['source']
            if 'duration' in a: note+='\n'+str(a['duration'])+' s'
            if a.get('transition') and a['transition'] not in note: note+='\n'+a['transition']
            if a.get('qa'): note+='\n'+a['qa']
        if a.get('overflow'):
            note+='\n[未排入版面的原文]\n'+a['overflow']
            pending.append(dict(page=i+1,reason='文字超出版心，已截断并把余文移入讲者备注',action='精简该页文字或改用更宽的版式'))
        if mode=='new' and not note.strip():
            note=str(a.get('claim',''))+'\n'+str(a.get('source',''))
            pending.append(dict(page=i+1,reason='讲稿缺失，已用主张与来源占位',action='补写讲稿后重跑'))
        if note.strip():s.notes_slide.notes_text_frame.text=note
    plan['page_pending']=pending
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError("need fresh destination")
    p=out/'deck.pptx'
    from dimensions import polish
    polish(pr,plan)
    if mode=='new' and plan.get('footer') is True:
        source_footers(pr,plan)
    pr.save(p)
    saved=load(p)
    report=inspect(saved)
    issues=[]
    changes=[]
    for i,s in enumerate(saved.slides):
        data=report['slides'][i]
        if not before or before[i]!=data: changes.append(i+1)
        data['notes']=s.notes_slide.notes_text_frame.text if s.has_notes_slide else ''
        if mode=='edit' and not pages[i].get('edits') and i+1 in changes:
            pending.append(dict(page=i+1,reason='未授权的页面发生了变化',action='核对该页原件与修改范围'))
        data['charts']=[dict(id=x.shape_id,series=[list(z.values) for z in x.chart.series]) for x in s.shapes if x.has_chart]
        data['pictures']=[dict(id=x.shape_id,sha256=digest_bytes(x.image.blob)) for x in s.shapes if hasattr(x,'image')]
        data['tables']=[[[c.text for c in r.cells] for r in x.table.rows] for x in s.shapes if x.has_table]
        for x in s.shapes:
            u,v,w,h=box(x)
            if None in (u,v,w,h) or min(u,v)<0 or u+w>pr.slide_width+100 or v+h>pr.slide_height+100:
                issues.append([i+1,x.name,'bounds'])
    if 'seconds' in plan:
        cues=[]
        for i,a in enumerate(pages):
            t=a['start']
            note=a.get('notes','')+' '+a.get('transition','')
            rough=len(re.findall(r'[\u3400-\u9fff]',note))/4+len(re.findall(r'[A-Za-z0-9]+',note))/2
            cues.append(dict(page=i+1,start=f'{t//60:02}:{t%60:02}',seconds=a['duration'],claim=a['claim'],source=a['source'],qa=a.get('qa'),transition=a.get('transition'),estimated_speech_seconds=round(rough,1),rehearse=rough>a['duration'],underfilled=rough<a['duration']*.45))
        write(out/'cues.json',dict(audience=plan.get('audience'),goal=plan.get('goal'),reserve=plan.get('reserve',0),pages=cues))
    write(out/'audit.json',report)
    try: preview=render(p)
    except Exception as e: preview=str(e)
    write(out/'record.json',dict(plan=plan,inputs={k:digest(plan[k]) for k in ('input','template') if plan.get(k)},
        output_sha256=digest(p),engine=pptx.__version__,changed_shapes_on_pages=changes,bounds=issues,preview=preview,status='needs visual and source review'))
    if p.parent.name!='.incomplete':print(p,preview,issues)
if __name__=='__main__':
    if sys.argv[1]=='inspect':
        print(json.dumps(inspect(load(sys.argv[2] if len(sys.argv)>2 else None)),ensure_ascii=False))
    else:
        f=Path(sys.argv[1]).resolve()
        out=Path(sys.argv[2]).resolve()
        plan=json.loads(f.read_text(encoding='utf-8-sig'))
        os.chdir(f.parent)
        out.mkdir(parents=True,exist_ok=True)
        check(not any(out.iterdir()),'use a fresh output directory')
        build(plan,out)


