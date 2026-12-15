"""Audit actual slide sizes, object bounds, grid and exported previews, in EMU."""
import json,sys,itertools,math
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.enum.shapes import PP_PLACEHOLDER as PH
WIDE=(12192000,6858000)
def size(pr):return (pr.slide_width,pr.slide_height)
def wide(pr):
    before=size(pr)
    if before==WIDE:return
    factor=[a/b for a,b in zip(WIDE,before)]
    original=[]
    for master in pr.slide_masters:
        for group in [master,*master.slide_layouts]:
            for x in group.placeholders:
                values=(x.left,x.top,x.width,x.height)
                if None not in values:original.append((x,values))
    pr.slide_width,pr.slide_height=WIDE
    pr._element.find(qn('p:sldSz')).attrib.pop('type',None)
    for x,values in original:
        x.left,x.top,x.width,x.height=[round(v*s) for v,s in zip(values,factor*2)]
def inspect(file,reference=None,expected=None):
    pr=Presentation(str(file))
    w,h=size(pr)
    wanted=size(Presentation(str(reference))) if reference else expected or size(pr)
    if (w,h)!=tuple(wanted):raise ValueError('Presentation size differs from source or requested format')
    info=dict(canvas_emu=[w,h],ratio=w/h,reference=str(reference) if reference else None,pages=[],outside=[],overlaps=[],image_stretch=[],preview='not rendered')
    for n,slide in enumerate(pr.slides,1):
        items=[];rects=[]
        for x in slide.shapes:
            if x.is_placeholder and x.has_text_frame and not x.text.strip() and not hasattr(x,'image'):continue
            vals=[x.left,x.top,x.width,x.height]
            if None in vals:
                info['outside'].append([n,x.shape_id,'unknown extent']);continue
            X,Y,W,H=vals
            if min(X,Y)<-120 or X+W>w+120 or Y+H>h+120:info['outside'].append([n,x.shape_id])
            kind='chart' if x.has_chart else 'table' if x.has_table else 'image' if hasattr(x,'image') else 'text' if x.has_text_frame and x.text.strip() else 'other'
            if kind=='image' and W and H:
                a,b=x.image.size
                rw=a*(1-x.crop_left-x.crop_right);rh=b*(1-x.crop_top-x.crop_bottom)
                if min(rw,rh)<=0 or abs((W/H)/(rw/rh)-1)>.015:info['image_stretch'].append([n,x.shape_id])
            items.append(dict(id=x.shape_id,kind=kind,rect_emu=vals))
            if kind!='other':rects.append((x.shape_id,X,Y,X+W,Y+H))
        for a,b in itertools.combinations(rects,2):
            if min(a[3],b[3])-max(a[1],b[1])>12700 and min(a[4],b[4])-max(a[2],b[2])>12700:
                info['overlaps'].append([n,a[0],b[0]])
        info['pages'].append(dict(page=n,layout=slide.slide_layout.name,master=str(slide.slide_layout.slide_master.part.partname),items=items))
    from text_fit import audit_page
    info.update(text_checks=[],text_overflow=[],text_collisions=[])
    p=Path(file).with_suffix('.pdf')
    if not p.exists():
        for i,s in enumerate(pr.slides,1):audit_page(s,i,None,info)
    if p.exists():
        import pymupdf as pdf
        with pdf.open(p) as doc:
            if len(doc)!=len(pr.slides):raise ValueError('PDF page count differs')
            dims=[]
            for i,page in enumerate(doc,1):
                audit_page(pr.slides[i-1],i,page,info)
                dims.append([round(page.rect.width,2),round(page.rect.height,2)])
                if any(abs(v-q/12700)>1 for v,q in zip(dims[-1],[w,h])):raise ValueError('PDF dimensions differ on page '+str(i))
                im=page.get_pixmap(matrix=pdf.Matrix(1.25,1.25))
                if im.is_unicolor:raise ValueError('Blank preview page '+str(i))
                if Path(file).name=='deck.pptx' and (p.parent/f'page-{i}.png').exists():
                    png=pdf.Pixmap(str(p.parent/f'page-{i}.png'))
                    if (im.width,im.height)!=(png.width,png.height):raise ValueError('Inconsistent PNG size')
            info['preview']=dict(pdf_pt=dims)
    return info
def audit(d,a,mode,log):
    ref=a.get('input') if mode=='revision' and a.get('input') else a.get('template')
    info=inspect(d/'deck.pptx',ref,WIDE)
    (d/'dimensions.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    log['canvas_emu']=info['canvas_emu']
    changed={(r['page'],r['id']) for r in log.get('changes',{}).get('changes',[]) if r['where']=='slide'}
    def flag(n,ids,method,cell=None):
        where=f' 第 {cell[0]} 行第 {cell[1]} 列' if cell else ''
        msg=f'第 {n} 页对象 {ids}{where} 文字可能溢出或重叠（{method}），请核对换行与字号。'
        log['review'].append(msg)
        touched=any((n,j) in changed for j in ids)
        if cell and touched:
            touched=any(r['page']==n and r['id'] in ids and r.get('cell')==cell and r['where']=='slide'
                        for r in log['changes']['changes'])
        if not a.get('input') or touched:
            log['pending'].append(dict(page=n,ids=ids,cell=cell,reason=msg))
    for rec in info['text_overflow']:flag(rec['page'],[rec['id']],rec['method'],rec.get('cell'))
    for n,i,j in info['text_collisions']:flag(n,[i,j],'pdf')
    unknown=[[r['page'],r['id']] for r in info['text_checks'] if r['method']=='manual']
    if unknown:log['review'].append('Inspect inherited text or rotation '+str(unknown))
    if changed and info['preview']=='not rendered':
        for change in log['changes']['changes']:
            pair=[change['page'],change['id']]
            cell=change.get('cell')
            if cell and any([i['page'],i['id']]==pair and i.get('cell')==cell and i.get('risk_at_12pt') is False for i in info['text_checks']):
                # A small edit in an inherited table cell still requires manual font review.
                continue
            if change['where']=='slide' and pair in unknown and len(change['new'])>len(change['old']):
                log['pending'].append(dict(page=pair[0],ids=[pair[1]],reason='延长文字使用继承字号或旋转。请实际渲染此页检查是否溢出。'))
    log['checks'].append('Text bounds by object. See dimensions.json for PDF, estimates and unmeasured text.')
    for f in ('outside','overlaps','image_stretch'):
        if info[f]:log['review'].append(f+': '+str(info[f]))
    log['checks'].append('Deck canvas, object bounds, image ratios and available preview sizes')
    if mode in ['paper','talk'] and info['outside']:raise ValueError('Content outside slide, inspect dimensions.json')
if __name__=='__main__':
    print(json.dumps(inspect(*sys.argv[1:]),ensure_ascii=False,indent=2))


def polish(pr,plan):
    """Coordinate title sizes across all newly composed slides, never touch originals."""
    from pptx.util import Pt
    from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from unicodedata import east_asian_width
    w,h=size(pr)
    if plan['mode']=='edit':return
    bare=not plan.get('template')
    titles=[]
    for i,(s,rec) in enumerate(zip(pr.slides,plan['pages']),1):
        t=s.shapes.title
        if t is not None and t.text.strip() and not rec.get('title_pt'):
            length=max(sum(1 if east_asian_width(ch) in 'WF' else .59 for ch in line) for line in t.text.splitlines())
            cap=min(32,int((t.width/12700-22)/max(.1,length*1.07)),int((t.height/12700-9)/1.4))
            titles.append((t,cap,max(18,rec.get('min_title',22))))
        if not bare:continue
        ink=RGBColor(20,51,75);teal=RGBColor(0,104,101)
        if t is not None:
            for p in t.text_frame.paragraphs:p.alignment=PP_ALIGN.LEFT;p.font.bold=True;p.font.color.rgb=ink
        top=t.top+t.height if t is not None else int(h*.19)
        below=[x.top for x in s.placeholders if ph_content(x) and x.top is not None and x.top>=top]
        if below and min(below)-top>Pt(3):
            shape=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,int(w*.055),top+Pt(1),int(w*.89),Pt(2))
            shape.name='Title rule';shape.fill.solid();shape.fill.fore_color.rgb=teal;shape.line.fill.background()
        for x in s.shapes:
            if x.has_text_frame and ph_content(x):
                for p in x.text_frame.paragraphs:
                    p.font.color.rgb=ink
                    if rec.get('caption') and p.text==rec['caption']:p.font.color.rgb=teal
            if x.has_table:
                tb=x.table;total=x.height;target=max(Pt(52),min(Pt(76),total//len(tb.rows)))
                if target*len(tb.rows)<total:
                    x.top+=int((total-target*len(tb.rows))*.5)
                    for row in tb.rows:row.height=target
                for j,row in enumerate(tb.rows):
                    for cell in row.cells:
                        cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                        for p in cell.text_frame.paragraphs:p.alignment=PP_ALIGN.CENTER;p.font.size=Pt(17)
        if max((x.top+x.height for x in s.shapes if x.top is not None and x.height is not None and (not x.is_placeholder or x.text.strip())),default=0)<h-Pt(31):
            val=str(rec.get('source','')).strip()
            if val and sum(1 if east_asian_width(c) in 'WF' else .6 for c in val)*12 < .79*w/12700:
                tb=s.shapes.add_textbox(int(w*.05),h-Pt(29),int(w*.90),Pt(24))
                tb.name='Page source';tb.text=val+'     /     '+str(i)
                p=tb.text_frame.paragraphs[0];p.font.size=Pt(12);p.font.color.rgb=teal
    if titles:
        common=min(q[1] for q in titles)
        for t,cap,floor in titles:
            if cap<floor:
                for p in t.text_frame.paragraphs:p.font.size=Pt(floor)
            else:
                for p in t.text_frame.paragraphs:p.font.size=Pt(max(floor,common))
def ph_content(shape):
    return shape.is_placeholder and shape.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.SUBTITLE)

