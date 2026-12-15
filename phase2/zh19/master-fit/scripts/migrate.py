"""Transfer the actual slide parts to a destination template. Keep chart workbooks."""
from office import *
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.packuri import PackURI
def role(o):
    if o.is_placeholder:
        k=o.placeholder_format.type
        if k in (PH.TITLE,PH.CENTER_TITLE):return 'title'
        if k==PH.SUBTITLE:return 'subtitle'
        if k in (PH.FOOTER,PH.SLIDE_NUMBER,PH.DATE):return 'footer'
    if o.has_chart or o.has_table or o.shape_type==SH.PICTURE:return 'media'
    if o.has_text_frame and o.text.strip():return 'body'
    return 'other'
def inset(rectangle,area):
    x,y,w,h=area;_,_,ow,oh=rectangle
    scale=min(w/max(.1,ow),h/max(.1,oh))
    return x+(w-ow*scale)/2,y+(h-oh*scale)/2,ow*scale,oh*scale
def scaled(b,source,dest):
    x,y,w,h=b;sw,sh=source;W,H=dest;k=min(W/sw,H/sh)
    return (W-sw*k)/2+x*k,(H-sh*k)/2+y*k,w*k,h*k
def bind(o,slot):
    if not o.is_placeholder or slot is None:return
    ph=o._element.xpath('.//p:ph')[0]
    ph.set('idx',str(slot.placeholder_format.idx))
    target=slot._element.xpath('.//p:ph')[0]
    ph.set('type',target.get('type','obj'))
def layout_page(j,index,s,l,sw,sh,W,H):
    source=(sw,sh);dest=(W,H);blocks=list(s.shapes)
    plans={o.shape_id:rect(o) for o in blocks}
    labels=[o for o in blocks if role(o) in ('body','subtitle')]
    media=[o for o in blocks if role(o)=='media']
    title=next((o for o in l.placeholders if role(o)=='title'),None)
    containers=slots(l)
    small=any(role(o)=='other' for o in blocks) or len(labels)>max(2,len(containers)) or len(media)>1
    if small:
        j.r['review'].append(f'Page {index}. Preserved composition as a single scaled arrangement. Check branding and spacing.')
    def assign(o,area,slot=None,stretch=False):
        original=plans[o.shape_id];bounds=area
        if role(o)=='media' and not stretch and (o.shape_type==SH.PICTURE or o.has_table):bounds=inset(original,area)
        if role(o)=='media' and o.has_table:
            ratio=bounds[2]/max(.1,original[2])
            for row in o.table.rows:row.height=int(row.height*ratio)
            for col in o.table.columns:col.width=int(col.width*ratio)
        if o.has_chart and o.chart.has_legend and not stretch:
            from pptx.enum.chart import XL_LEGEND_POSITION
            legend=o.chart.legend
            legend.include_in_layout=False
            legend.position=XL_LEGEND_POSITION.BOTTOM if bounds[2]>=bounds[3]*1.35 else XL_LEGEND_POSITION.RIGHT
            legend.font.size=Pt(11)
            j.r.setdefault('legend_layout',[]).append([index,o.shape_id,'outside plot'])
        bind(o,slot);place(o,bounds)
        if role(o) in ('title','subtitle','body') and o.has_text_frame:
            w,h=bounds[2:]
            pt=textsize(j,o.text,w,h,29 if role(o)=='title' else 21,13,index)
            t=o.text_frame;t.word_wrap=True
            for p in t.paragraphs:
                p.font.size=Pt(min(p.font.size.pt if p.font.size else pt,pt))
                for r in p.runs:
                    if r.font.size and r.font.size.pt>pt:r.font.size=Pt(pt)
        j.record(index,id=o.shape_id,role=role(o),from_pt=original,to_pt=[round(x,2) for x in bounds],layout=l.name)
    if small:
        for o in blocks:assign(o,scaled(plans[o.shape_id],source,dest),stretch=True)
        return
    for o in blocks:
        if role(o)=='title':
            assign(o,rect(title) if title is not None else (.06*W,.04*H,.88*W,.15*H),title)
        if role(o)=='footer':assign(o,scaled(plans[o.shape_id],source,dest))
    X,Y,B,D=rect(containers[0]) if containers else (.06*W,.23*H,.88*W,.64*H)
    if len(containers)>1:
        boxes=list(map(rect,containers))
        X=min(b[0] for b in boxes);Y=min(b[1] for b in boxes)
        B=max(b[0]+b[2] for b in boxes)-X;D=max(b[1]+b[3] for b in boxes)-Y
    if len(labels)==1 and media:
        first,second=(rect(containers[0]),rect(containers[1])) if len(containers)>=2 else ((X,Y,B*.37,D),(X+B*.415,Y,B*.585,D))
        assign(labels[0],first,containers[0] if containers else None)
        assign(media[0],second)
    else:
        for i,o in enumerate(labels):
            slot=containers[i] if i<len(containers) else None
            r=rect(slot) if slot is not None and len(containers)>=len(labels) else (X+i*B/len(labels),Y,B/len(labels)-8,D)
            if media:r=(r[0],r[1],r[2],min(D*.27,r[3]))
            assign(o,r,slot)
        if media:assign(media[0],(X,Y+D*.32,B,D*.68) if labels else (X,Y,B,D))
def swap(part,typ,new):
    for r in list(part.rels.values()):
        if r.reltype==typ:part.drop_rel(r.rId)
    part.relate_to(new,typ)
def migrate(j):
    a=j.a;need(a.template and a.template.resolve()!=j.file,'Choose a distinct target template')
    j.register(a.template)
    original=check_archive(j.file)
    src=Presentation(str(j.file));dst=Presentation(str(a.template))
    srcsize=dims(src);dsize=dims(dst);clean(dst)
    targets={}
    for entry in a.page:
        key,sep,l=entry.partition('=')
        need(sep and l.strip() and key.isdecimal() and int(key) not in targets and 1<=int(key)<=len(src.slides),'--page NUMBER=layout')
        targets[int(key)]=l.strip()
    expected=[signature(s) for s in src.slides]
    need(expected,'The source deck has no pages')
    # Name collisions are resolved before saving. All imported parts retain native relationships.
    prior={id(part) for part in dst.part.package.iter_parts()}
    for i,s in enumerate(src.slides,1):
        cover=any(role(o)=='subtitle' for o in s.shapes)
        count=max(1,sum(role(o) in ('body','subtitle') for o in s.shapes))
        try:l=pick(dst,targets.get(i,a.layout),cover,count)
        except ValueError as e:
            j.flag(i,e);l=pick(dst,None,cover,count)
        layout_page(j,i,s,l,*srcsize,*dsize)
        swap(s.part,RT.SLIDE_LAYOUT,l.part)
        if s.has_notes_slide:
            swap(s.notes_slide.part,RT.NOTES_MASTER,dst.notes_master.part)
        rid=dst.part.relate_to(s.part,RT.SLIDE)
        dst.slides._sldIdLst.add_sldId(rid)
        j.r['changes'].append([i,'layout',l.name])
        if any(r.is_external for r in s.part.rels.values()):j.r['review'].append(f'Check external relationships on page {i}')
    parts=list(dst.part.package.iter_parts());used=set()
    for p in sorted(parts,key=lambda o:id(o) not in prior):
        n=str(p.partname)
        if n in used:
            stem,ext=n.rsplit('.',1)
            name=next(f'{stem}_m{i}.{ext}' for i in range(1,10000) if f'{stem}_m{i}.{ext}' not in used)
            p.partname=PackURI(name)
        used.add(str(p.partname))
    save(j.out/'mapping.json',j.r['evidence'])
    dest=j.out/('draft.pptx' if j.r['uncertainty'] else 'deck.pptx')
    dst.save(str(dest))
    new=Presentation(str(dest))
    need(expected==[signature(s) for s in new.slides],'Verify changed slide objects or notes')
    actual=check_archive(dest)
    need(original==actual,'Check embedded objects and workbook hashes')
    need([s.slide_layout.name for s in new.slides]==[c[2] for c in j.r['changes']],'Slide layout binding failed')
    j.r['workbooks_and_embeddings']=actual
    j.r['review'].append('Inspect master decoration, theme colors, grouped shapes, animations and links in a compatible editor.')
    finish(j,dest,size(dst),len(expected))
def main(kind):
    p=pgparser('Adapt editable PowerPoint slides to a real target template')
    p.add_argument('--page',action='append',default=[])
    run(p,migrate)
