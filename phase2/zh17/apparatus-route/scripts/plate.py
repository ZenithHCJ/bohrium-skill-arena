"""One scene, live SVG labels and vector PDF with local, subset fonts."""
import json, math, re, hashlib, os, sys
from pathlib import Path
from xml.etree import ElementTree as ET
import pymupdf as pdf

INK='#15334B'
TEAL='#006E68'
RED='#B04522'
BLUE='#345DAD'
MUTED='#49647A'
WHITE='#FFFFFF'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def unique(pairs):
    d=dict(pairs)
    need(len(d)==len(pairs),'Duplicate key in JSON')
    return d
def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rgb(c):return tuple(v/255 for v in bytes.fromhex(c.lstrip('#')))
def fmt(points):return ' '.join(f'{x:.3f},{y:.3f}' for x,y in points)
def obj(container,tag,**args):
    return ET.SubElement(container,tag,{k.replace('_','-'):str(v) for k,v in args.items()})
def write_result(out,record,plan):
    """Emit result.json beside the working record; preserve the original contract."""
    case=(plan or {}).get('case_id')
    res=dict(case_id=case,status=record.get('status'),deliverable=record.get('deliverable'),
             artifacts=record.get('artifacts') or record.get('sha256') or {},
             sources=record.get('sources') or {},pending=record.get('pending') or [],
             review=record.get('review') or [],repairs=record.get('repairs') or [])
    ci=Path('/input/case.json')
    if ci.is_file():
        try:
            contract=json.loads(ci.read_text(encoding='utf-8-sig')).get('output_contract')
        except Exception:
            contract=None
        if isinstance(contract,dict):
            merged=dict(contract)
            for k,v in res.items():merged.setdefault(k,v)
            merged['case_id']=case
            res=merged
    Path(out).mkdir(parents=True,exist_ok=True)
    (Path(out)/'result.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf8')
def launch(render):
    from uuid import uuid4
    import argparse
    ap=argparse.ArgumentParser(description='Draw one evidence-linked figure from a UTF-8 JSON plan into a fresh output folder.')
    ap.add_argument('plan',type=Path,help='JSON plan; material paths resolve relative to this file')
    ap.add_argument('out',type=Path,help='fresh output folder; writes figure.svg/pdf/png and provenance.json')
    args=ap.parse_args()
    f=args.plan.resolve();target=args.out.resolve()
    r=dict(repairs=[],pending=[],review=['Compare the result and legibility with original material.'])
    try:
        a=json.loads(f.read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
        r.update(case_id=a.get('case_id'),plan_sha256=digest(f),engine=pdf.VersionBind)
        need(type(a.get('strict',False)) is bool,'strict must be true or false')
        os.chdir(f.parent)
        if target.exists():
            need(not a.get('strict'),'Use a fresh directory')
            target=next(target.with_name(target.name+'-'+str(i)) for i in range(2,10000) if not target.with_name(target.name+'-'+str(i)).exists())
            r['repairs'].append(['new folder',target.name])
        target.parent.mkdir(parents=True,exist_ok=True)
        stage=target.with_name('.incomplete-'+uuid4().hex)
        render(a,r,stage)
        need(digest(f)==r['plan_sha256'],'Plan changed while drawing')
        r['status']='partial' if r['pending'] else 'repaired' if r['repairs'] else 'complete'
        save(stage/'provenance.json',r)
        stage.rename(target)
        write_result(target,r,a)
    except Exception as exc:
        error=type(exc).__name__+' '+str(exc)
        if not target.exists():
            target.mkdir(parents=True,exist_ok=False)
            save(target/'review.json',dict(status='blocked',error=error,repairs=r['repairs'],pending=r['pending'],action='Correct the source or instructions, then rerun. Original files were not edited.'))
        raise SystemExit(error)
    print(r['status'],target)
def issue(a,r,key,why,raw):
    need(not a.get('strict') and not a.get('preserve'),str(why))
    r['pending'].append(dict(item=key,reason=str(why),original=raw))
def credit(a,r):
    text=a.get('credit') or Path(a['source']).name
    return ('待核稿 · '+str(len(r['pending']))+' 项未采用    /    ' if r['pending'] else '')+text
def render_dpi(a,r,w,h):
    dpi=a.get('dpi',144)
    if 'dpi' not in a and not a.get('strict') and w*h*4>=60e6:
        dpi=int(72*math.sqrt(59e6/(w*h)))
        r['repairs'].append(['preview dpi',dpi])
    return dpi
class Plate:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(w),height=str(h),viewBox=f'0 0 {w} {h}')
        self.doc=pdf.open()
        self.page=self.doc.new_page(width=w,height=h)
        self.font={'plain':pdf.Font('helv'),'strong':pdf.Font('hebo'),'east':pdf.Font('cjk')}
        self.live={};self.boxes={};self.fixes=[]
        self.box(0,0,w,h,WHITE)
    def box(self,x,y,w,h,color,key=None,line=None):
        need(min(x,y,w,h)>=0 and x+w<=self.w+.01 and y+h<=self.h+.01,'Box outside canvas '+str(key))
        el=obj(self.svg,'rect',x=x,y=y,width=w,height=h,fill=color)
        if key:el.set('id',key)
        if line:el.set('stroke',line);el.set('stroke-width','1.6')
        if w*h:self.page.draw_rect((x,y,x+w,y+h),color=rgb(line) if line else None,fill=rgb(color),width=1.6)
        return el
    def path(self,p,c=INK,width=3,key=None,dash=False,fill=False):
        tag='polygon' if fill else 'polyline'
        e=obj(self.svg,tag,points=fmt(p),stroke=c,stroke_width=width,fill=c if fill else 'none',stroke_linejoin='round')
        if key:e.set('id',key)
        if dash:e.set('stroke-dasharray','9 6')
        self.page.draw_polyline(p,color=rgb(c),width=width,fill=rgb(c) if fill else None,
                                closePath=fill,lineJoin=1,dashes='[9 6] 0' if dash else None)
    def text(self,key,x,y,s,size,space,c=INK,bold=False,center=False):
        s=str(s).strip()
        if re.search(r'[\r\n\t]',s):
            s=re.sub(r'[\r\n\t]+',' ',s).strip()
            self.fixes.append(('repair',key,'newline collapsed to space'))
        need(s and key not in self.live,'Missing or duplicate label '+key)
        primary='strong' if bold else 'plain'
        runs=[];dropped=[]
        for ch in s:
            k=primary if self.font[primary].has_glyph(ord(ch)) else 'east'
            if not self.font[k].has_glyph(ord(ch)):
                dropped.append(ch)
                if 0x1F300<=ord(ch)<=0x1FAFF and len(s)>1:continue
                k,ch=primary,'?'
            if not runs or runs[-1][0]!=k:runs.append([k,''])
            runs[-1][1]+=ch
        if dropped:
            missing=''.join(dropped)
            if any(not 0x1F300<=ord(ch)<=0x1FAFF for ch in missing) or len(missing)==len(s):
                self.fixes.append(('pending',key,missing))
            else:
                self.fixes.append(('repair',key,'dropped unsupported glyphs: '+missing))
            s=''.join(t for _,t in runs)
            if not s:
                s='[unsupported]';runs=[[primary,s]]
        units=sum(self.font[k].text_length(t,fontsize=1) for k,t in runs)
        n=min(size,int(space/(max(.01,units)*1.06)))
        need(n>=14,'Shorten '+key+' or enlarge its panel')
        left=x-(units*n/2 if center else 0)
        need(left>=0 and left+units*n<=self.w+1 and n<=y<=self.h-n*.17,'Text outside canvas '+key)
        self.boxes[key]=[left,y-n,left+n*units,y+.2*n]
        self.live[key]=s
        tag=obj(self.svg,'text',id=key,x=x,y=y,font_family='Arial, Microsoft YaHei, Noto Sans CJK SC, sans-serif',
                font_size=n,font_weight='bold' if bold else 'normal',fill=c,text_anchor='middle' if center else 'start')
        tag.text=s
        for k,t in runs:
            font=self.font[k]
            self.page.insert_font(fontname=k,fontbuffer=font.buffer)
            self.page.insert_text((left,y),t,fontsize=n,fontname=k,color=rgb(c))
            left+=font.text_length(t,fontsize=n)
    def export(self,d,report,dpi):
        for kind,key,detail in self.fixes:
            if kind=='repair':report.setdefault('repairs',[]).append([key,detail])
            else:report.setdefault('pending',[]).append(dict(item=key,reason='Check unavailable glyphs (omitted or marked ?): '+detail,action='replace unsupported characters or supply a covering font'))
        need(type(dpi)==int and 72<=dpi<=600 and self.w*self.h*(dpi/72)**2<60e6,'Check DPI or split canvas')
        d.mkdir(parents=True,exist_ok=False)
        ET.ElementTree(self.svg).write(d/'figure.svg',encoding='utf-8')
        self.doc.subset_fonts()
        self.doc.save(d/'figure.pdf',garbage=4,deflate=True)
        self.doc.close()
        root=ET.parse(d/'figure.svg').getroot()
        ids=[e.get('id') for e in root.iter() if e.get('id')]
        need(len(ids)==len(set(ids)) and {e.get('id'):e.text for e in root.findall('{*}text')}==self.live,'SVG label or ID mismatch')
        with pdf.open(d/'figure.pdf') as doc:
            txt=''.join(doc[0].get_text().split())
            lost=[k for k,s in self.live.items() if ''.join(s.split()) not in txt]
            need(not lost,'Review PDF text extraction '+str(lost))
            need(all(doc.extract_font(f[0])[3] for f in doc[0].get_fonts()),'Unembedded font')
            p=doc[0].get_pixmap(dpi=dpi)
            p.save(d/'figure.png')
            check=pdf.Pixmap(str(d/'figure.png'))
            need(not p.is_unicolor and p.digest==check.digest,'PNG does not round-trip')
            report.update(fonts=[f[3] for f in doc[0].get_fonts()],labels=len(self.live),pixel_size=[p.width,p.height],dpi=dpi)
        report['sha256']={p.name:digest(p) for p in d.glob('figure.*')}
        return root

