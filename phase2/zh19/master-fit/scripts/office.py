"""Shared PPTX geometry, integrity checks and optional real rendering."""
from entry import *
from zipfile import ZipFile
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER as PH, MSO_SHAPE_TYPE as SH
from pptx.enum.text import MSO_AUTO_SIZE,MSO_ANCHOR,PP_ALIGN
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from lxml import etree as ET
import subprocess,tempfile,shutil,unicodedata
from io import BytesIO
import pymupdf as pdf
from PIL import Image
NAVY='183651';CYAN='007B70';SLATE='425971'
def size(p):return [int(p.slide_width),int(p.slide_height)]
def dims(p):return [n/12700 for n in size(p)]
def units(s):return sum(1 if unicodedata.east_asian_width(c) in 'WFA' else .56 for c in s)
def rect(x):return [n/12700 for n in (x.left,x.top,x.width,x.height)]
def place(o,box):o.left,o.top,o.width,o.height=[Pt(i) for i in box]
def native_text(slide,x,y,w,h):return slide.shapes.add_textbox(*[Pt(n) for n in (x,y,w,h)])
def box(o,s,pt,col=NAVY,bold=False,align=PP_ALIGN.LEFT):
    t=o.text_frame;t.clear();t.auto_size=MSO_AUTO_SIZE.NONE
    t.vertical_anchor=MSO_ANCHOR.MIDDLE;t.word_wrap=True
    t.margin_bottom=t.margin_top=t.margin_left=t.margin_right=0
    for i,line in enumerate(s.split('\n')):
        p=t.paragraphs[0] if not i else t.add_paragraph()
        p.alignment=align;p.line_spacing=1.1;p.space_after=p.space_before=Pt(0)
        e=p._p.get_or_add_pPr();e.set('marL','0');e.set('indent','0')
        ET.SubElement(e,qn('a:buNone'))
        r=p.add_run();r.text=line
        r.font.bold=bold;r.font.size=Pt(pt);r.font.color.rgb=RGBColor.from_string(col)
        r.font.name='Calibri'
        ET.SubElement(r._r.get_or_add_rPr(),qn('a:ea'),typeface='Microsoft YaHei')
    return o
def textsize(j,s,w,h,start,minimum,n):
    for z in range(start,minimum-1,-1):
        lines=sum(max(1,math.ceil(units(row)*z*1.1/max(1,w-6))) for row in s.split('\n'))
        if lines*z*1.45<=h:return z
    j.flag(n,'Dense text. Shorten or reflow in the target editor.')
    return minimum
def clean(p):
    # Only alter the in-memory template. Keep all actual master and layout parts.
    ids=p.slides._sldIdLst
    for s in list(ids):
        p.part.drop_rel(s.rId);ids.remove(s)
def slots(layout):
    items=[o for o in layout.placeholders if o.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.SUBTITLE,PH.PICTURE) and all(v is not None for v in (o.left,o.top,o.width,o.height))]
    return sorted(items,key=lambda x:(x.left,x.top))
def pick(p,forced=None,cover=False,count=1):
    layouts=[x for m in p.slide_masters for x in m.slide_layouts]
    if forced:
        match=[l for l in layouts if l.name.strip().casefold()==forced.strip().casefold()]
        need(len(match)==1,'Specify unique layout from '+', '.join(l.name for l in layouts))
        return match[0]
    def score(l):
        props=[s.placeholder_format.type for s in l.placeholders]
        return (int(PH.TITLE not in props and PH.CENTER_TITLE not in props),int((PH.SUBTITLE in props)!=cover),abs(len(slots(l))-count),int(PH.OBJECT not in props))
    return min(layouts,key=score)
def note(s):return s.notes_slide.notes_text_frame.text if s.has_notes_slide else ''
def signature(sl):
    vals=[]
    for o in sl.shapes:
        if o.has_text_frame and o.text:vals.append(['text',o.text])
        if o.has_table:vals.append(['table',[[c.text for c in r.cells] for r in o.table.rows]])
        if o.has_chart:
            vals.append(['chart',str(o.chart.chart_type),[[ser.name,list(ser.values)] for ser in o.chart.series],[[str(c.label) for c in plot.categories] for plot in o.chart.plots]])
        if o.shape_type==SH.PICTURE:vals.append(['image',hashlib.sha256(o.image.blob).hexdigest()])
    return vals,note(sl)
def check_archive(f):
    import posixpath,urllib.parse
    with ZipFile(f) as z:
        names=z.namelist()
        need(not z.testzip() and len(set(names))==len(names),'Invalid or duplicated Office part')
        for n in names:
            if not n.endswith('.rels'):continue
            base=posixpath.dirname(posixpath.dirname(n))
            for r in ET.fromstring(z.read(n)):
                if r.get('TargetMode')=='External':continue
                t=urllib.parse.unquote(r.get('Target').split('#')[0])
                dest=posixpath.normpath(posixpath.join(base,t)).lstrip('/')
                need(dest in names,'Missing relationship '+dest)
        return sorted(hashlib.sha256(z.read(n)).hexdigest() for n in names if n.startswith('ppt/embeddings/'))
def finish(j,f,expected,count):
    check_archive(f)
    pr=Presentation(str(f));W,H=dims(pr)
    need(len(pr.slides)==count and size(pr)==expected,'Page count or dimensions changed')
    j.r.update(deliverable=f.name,slide_count=count,canvas_emu=expected,layouts=[s.slide_layout.name for s in pr.slides])
    for i,s in enumerate(pr.slides,1):
        for o in s.shapes:
            try:x,y,w,h=rect(o)
            except (TypeError,ValueError):continue
            if x< -1 or y< -1 or x+w>W+1 or y+h>H+1:
                j.r['review'].append(f'Inspect page {i}, object {o.shape_id} near canvas edge.')
    exe=shutil.which('soffice') or shutil.which('libreoffice')
    if not exe or j.a.preview=='skip':
        j.r['preview_status']='skipped' if j.a.preview=='skip' else 'renderer_unavailable'
        msg='No automatic preview. Export in the intended editor and verify fonts, crops and page count.'
        if j.a.preview=='required':j.flag('preview',msg)
        else:j.r['review'].append(msg)
        return
    try:
        with tempfile.TemporaryDirectory() as td:
            cmd=[exe,'-env:UserInstallation='+Path(td).resolve().as_uri(),'--headless','--convert-to','pdf','--outdir',str(j.out),str(f)]
            subprocess.run(cmd,capture_output=True,timeout=80,check=True)
        with pdf.open(f.with_suffix('.pdf')) as doc:
            need(len(doc)==count,'Preview page count')
            for i,page in enumerate(doc,1):
                pix=page.get_pixmap(dpi=108)
                need(not pix.is_unicolor and abs(page.rect.width-W)<1 and abs(page.rect.height-H)<1,'Check rendering at page '+str(i))
                pix.save(j.out/f'page-{i:02}.png')
        j.r.update(preview_pages=count,preview_status='rendered')
    except Exception as e:
        j.r['preview_status']='incomplete'
        j.flag('preview','Render in the intended editor. '+type(e).__name__)
def pgparser(t):
    p=parser(t,figure=False)
    p.add_argument('--preview',choices=['auto','required','skip'],default='auto')
    p.add_argument('--template',type=Path)
    p.add_argument('--layout')
    return p
