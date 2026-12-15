"""One drawing list, editable SVG and vector PDF, rasterize the PDF for review."""
from entry import *
import pymupdf as fitz
from xml.sax.saxutils import escape,quoteattr
from functools import lru_cache

INK='#183450';TEAL='#00796F';BLUE='#3668B0';RED='#B74A2A';GRAY='#526A7C';RULE='#CDDAE2';PALE='#EFF6F7'
def rgb(c):return tuple(int(c[i:i+2],16)/255 for i in (1,3,5))
def mix(a,b,t):
    return '#'+''.join('%02X'%round(255*(x+(y-x)*t)) for x,y in zip(rgb(a),rgb(b)))
@lru_cache(None)
def font():return fitz.Font('cjk')
@lru_cache(None)
def symbols():
    candidates=[]
    custom=os.getenv('FIGURE_SYMBOL_FONT')
    if custom and Path(custom).suffix.lower() in ('.ttf','.otf','.ttc'):
        candidates.append(Path(custom))
    system_root=os.getenv('SystemRoot') if os.name=='nt' else None
    if system_root:
        candidates.append(Path(system_root)/'Fonts'/'seguisym.ttf')
    candidates.extend([Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                       Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'),
                       Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf')])
    for path in candidates:
        if not path.is_file():continue
        try:
            candidate=fitz.Font(fontfile=str(path))
            if candidate.has_glyph(0x2212):return candidate
        except (RuntimeError,ValueError,OSError):continue
    return fitz.Font('helv')
def runs(txt):
    prev=None;run=''
    for ch in txt:
        f=font() if font().has_glyph(ord(ch)) else symbols()
        if prev!=f and run:yield prev,run;run=''
        prev=f;run+=ch
    if run:yield prev,run
def length(s,pt):return sum(f.text_length(t,fontsize=pt) for f,t in runs(str(s)))
def lines(s,pt,width):
    out=[]
    for t in str(s).split('\n'):
        row=''
        for part in re.findall(r'[A-Za-z0-9%.+_−⁻/·-]+|\s+|.',t):
            if row and length(row+part,pt)>width:
                if part in '。，、；：！？）】”' and len(row)>2:
                    out.append(row[:-2].rstrip());row=row[-2:]
                else:out.append(row.rstrip());row=''
            if length(part,pt)>width:
                for ch in part:
                    if row and length(row+ch,pt)>width:out.append(row);row=''
                    row+=ch
            else:row+=part if row else part.lstrip()
        if row:out.append(row.rstrip())
    return out
def fit(s,pt,w,minimum=10):
    return max(minimum,min(pt,w/max(.01,length(s,1))))
class Ink:
    def __init__(self,w,h):
        self.w,self.h=int(w),int(h)
        self.pdf=fitz.open();self.p=self.pdf.new_page(width=self.w,height=self.h)
        self.p.insert_font(fontname='Research',fontbuffer=font().buffer)
        self.p.insert_font(fontname='SymbolsExtra',fontbuffer=symbols().buffer)
        self.missing=set()
        self.svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}pt" height="{self.h}pt" viewBox="0 0 {self.w} {self.h}">']
        self.group_id=None;self.box(0,0,w,h,'#FFFFFF')
    def group(self,id):
        if self.group_id:self.svg.append('</g>')
        self.svg.append('<g id='+quoteattr(id)+'>');self.group_id=id
    def box(self,x,y,w,h,c,outline=None,lw=1):
        if w<=0 or h<=0:return
        self.p.draw_rect((x,y,x+w,y+h),width=lw,color=rgb(outline) if outline else None,fill=rgb(c))
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{outline or "none"}" stroke-width="{lw}"/>')
    def poly(self,pts,c=INK,lw=1.6,dash=False,fill=False):
        self.p.draw_polyline(pts,color=rgb(c),width=lw,dashes='[5 4] 0' if dash else None,fill=rgb(c) if fill else None,closePath=fill)
        xy=' '.join(f'{x},{y}' for x,y in pts)
        self.svg.append(f'<polyline points="{xy}" stroke="{c}" stroke-width="{lw}" fill="{c if fill else "none"}" stroke-dasharray="{"5 4" if dash else "none"}"/>')
    def dot(self,x,y,r,c):
        self.p.draw_circle((x,y),r,fill=rgb(c),color=None)
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    def text(self,x,y,s,pt=14,c=INK,align='left',bold=False):
        s=str(s)
        if not s:return
        dx={'left':0,'center':.5,'right':1}[align]*length(s,pt)
        x-=dx
        cur=x
        for f,part in runs(s):
            self.missing.update(ch for ch in part if not f.has_glyph(ord(ch)))
            self.p.insert_text((cur,y),part,fontsize=pt,fontname='Research' if f is font() else 'SymbolsExtra',color=rgb(c),render_mode=2 if bold else 0,border_width=.018,fill=rgb(c))
            cur+=f.text_length(part,fontsize=pt)
        self.svg.append(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{pt:.3f}" fill="{c}" font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif" font-weight="{"bold" if bold else "normal"}">{escape(s)}</text>')
    def block(self,x,y,s,w,pt=15,c=INK,gap=1.45):
        for row in lines(s,pt,w):
            self.text(x,y,row,pt,c);y+=pt*gap
        return y
    def export(self,j):
        if self.group_id:self.svg.append('</g>')
        self.svg.append('</svg>')
        import xml.etree.ElementTree as et
        obj='\n'.join(self.svg);et.fromstring(obj)
        (j.out/'figure.svg').write_text(obj,encoding='utf8')
        if self.missing:j.flag('PDF','Check missing glyphs: '+''.join(sorted(self.missing)))
        j.r['canvas_pt']=[self.w,self.h]
        dpi=j.a.dpi
        need(60<=dpi<=600,'Choose 60 to 600 dpi')
        if self.w*self.h*(dpi/72)**2>32e6:
            dpi=max(1,int(72*(32e6/(self.w*self.h))**.5))
            j.flag('dpi',f'Large image. PNG rendered at {dpi} dpi. Use the vector original for print.')
        j.r['png_dpi']=dpi
        try:self.pdf.subset_fonts()
        except Exception:j.r['review'].append('Check embedded font size')
        self.pdf.save(j.out/'figure.pdf',garbage=4,deflate=True)
        self.pdf.close()
        with fitz.open(j.out/'figure.pdf') as d:
            px=d[0].get_pixmap(dpi=dpi)
            need(len(d)==1 and not px.is_unicolor,'Blank preview')
            px.save(j.out/'figure.png')
            j.r['preview_px']=[px.width,px.height]
        j.r['review'].append('Compare wording, line breaks and editable elements against the source.')
