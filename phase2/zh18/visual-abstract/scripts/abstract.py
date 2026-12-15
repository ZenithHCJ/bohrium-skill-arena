"""Single-page visual abstract and guarded source edits."""
from pathlib import Path
import sys,os,json,math,hashlib,shutil,subprocess,unicodedata
import xml.etree.ElementTree as ET
import pymupdf as pdf
from local_edit import patch
def check(b,t):
    if not b: raise ValueError(t)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def draw(a,out):
    root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1200',height='675',viewBox='0 0 1200 675')
    def el(p,k,**kw):return ET.SubElement(p,k,{x.replace('_','-'):str(v) for x,v in kw.items()})
    ink='#132e42'
    teal='#00786e'
    gold='#a84920'
    def txt(g,key,x,y,s,n,w,color=ink):
        cost=sum(1 if unicodedata.east_asian_width(c) in 'WF' else .57 for c in s)
        check(s.strip() and cost*n<=w and '\n' not in s,'shorten '+key)
        el(g,'text',id=key,x=x,y=y,font_size=n,font_family=a.get('font','Arial'),fill=color).text=s
    el(root,'rect',width=1200,height=675,fill='#ffffff')
    txt(root,'title',44,62,a['title'],34,1110)
    el(root,'rect',x=44,y=90,width=1112,height=3,fill=teal)
    for i,k in enumerate(('question','method','result','scope')):
        b=a[k]
        if isinstance(b['lines'],str):
            import re
            lines=['']
            cap=[19,19,24,46][i]
            for word in re.findall(r'[A-Za-z0-9.µ%+-]+|.',b['lines']):
                trial=lines[-1]+word
                if sum(1 if unicodedata.east_asian_width(c) in 'WF' else .57 for c in trial)>cap:
                    lines.append(word)
                else:lines[-1]=trial
            b['lines']=[t.strip() for t in lines]
        check(b['source'].strip() and 1<=len(b['lines'])<=(2 if k=='scope' and a.get('credit') else 3),k)
        g=el(root,'g',id=k)
        el(g,'title').text=b['source']
        x,y,w=[(44,143,465),(44,324,465),(577,143,580),(44,553,1115)][i]
        if i==2:el(g,'rect',x=x-14,y=y-29,width=610,height=155,rx=8,fill='#e4f4f1')
        txt(g,k+'-head',x,y,b['label'],18,w,gold if i==3 else teal)
        for j,t in enumerate(b['lines']):
            txt(g,k+str(j),x,y+39+32*j,t,23,w,teal if i==2 else ink)
            if i==2:g[-1].set('font-weight','700')
    el(root,'rect',x=532,y=120,width=2,height=355,fill='#c2d5db')
    el(root,'rect',x=44,y=508,width=1112,height=2,fill='#c2d5db')
    if 'values' in a:
        c=a['values']
        rows=c['rows']
        check(1<=len(rows)<=4 and c['unit'].strip(),'1–4 comparable values with unit')
        vals=[float(r[1]) for r in rows]
        check(all(math.isfinite(v) for v in vals),'finite values only')
        lo,hi=min(0,*vals),max(0,*vals)
        def scale(z):return 723+270*(z-lo)/(hi-lo or 1)
        g=el(root,'g',id='values')
        txt(g,'unit',577,289,c['legend']+' ('+c['unit']+')',18,576)
        el(g,'rect',x=scale(0),y=300,width=1,height=len(rows)*43,fill=ink)
        for i,(key,val,ref) in enumerate(rows):
            check(ref.strip(),'locate each value')
            v=vals[i]
            y=328+i*43
            h=el(g,'g',id='row'+str(i))
            el(h,'title').text=ref
            txt(h,'key'+str(i),577,y,key,18,140)
            el(h,'rect',x= min(scale(v),scale(0)),y=y-18,width=abs(scale(v)-scale(0)),height=18,fill=teal if v>=0 else gold)
            txt(h,'value'+str(i),1007,y,str(val),18,145)
    else:
        t=a['visual']
        check(t['source'].strip() and len(t['steps']) in (2,3),'ordered stages')
        g=el(root,'g',id='sequence')
        el(g,'title').text=t['source']
        for i,name in enumerate(t['steps']):
            x=583+193*i
            el(g,'circle',cx=x+24,cy=353,r=23,fill=teal)
            txt(g,'order'+str(i),x+17,361,str(i+1),22,30,'white')
            txt(g,'step'+str(i),x,411,name,18,185)
            if i: el(g,'path',d=f'M{x-115} 353 h92 l-10 -7 m10 7 l-10 7',stroke=ink,fill='none',stroke_width=2)
        txt(g,'legend',578,464,t['legend'],17,565)
    if a.get('credit'):
        txt(root,'credit',44,668,a['credit'],14,1110)
    ET.ElementTree(root).write(out,encoding='utf-8',xml_declaration=True)
def compact(title,sections,steps,legend,source):
    """Four lists of short lines, ordered stages with an explicit key."""
    if len(sections)!=4:raise ValueError("four sections")
    plan=dict(title=title,font="sans-serif",visual=dict(steps=steps,legend=legend,source=source))
    for k,n,lines in zip(["question","method","result","scope"],["研究问题","测量方法","主要发现","适用范围"],sections):
        plan[k]=dict(label=n,lines=lines,source=source)
    return plan
if __name__=='__main__':
    f=Path(sys.argv[1]).resolve()    
    out=Path(sys.argv[2]).resolve()
    os.chdir(f.parent)
    a=json.loads(f.read_text(encoding='utf-8-sig'))
    out.mkdir(parents=True,exist_ok=False)
    svg=out/'figure.svg'
    if 'input' in a:
        check(all(e[3].strip() for e in a['edits']),'missing edit citation')
        record=patch(Path(a['input']),svg,[e[:3] for e in a['edits']])
    else:
        draw(a,svg)
        record={}
    record.update(plan=a,svg=sha(svg),status='source saved, render pending')
    def save(): (out/'evidence.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    save()
    p=out/'figure.pdf'
    if shutil.which('inkscape'):
        subprocess.run(['inkscape',str(svg),'--export-filename='+str(p)],check=True,timeout=60)
    else:
        d=pdf.open(svg)
        p.write_bytes(d.convert_to_pdf())
    doc=pdf.open(p)
    page=doc[0]
    pix=page.get_pixmap(dpi=a.get('dpi',192))
    pix.save(out/'figure.png')
    record.update(size=[pix.width,pix.height],pdf=sha(p),png=sha(out/'figure.png'),status='inspect labels, clipping, fonts and scientific scope')
    save()
