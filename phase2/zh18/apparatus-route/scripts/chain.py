"""Two banks of three device ports. Flow follows the specified order."""
from pathlib import Path
import sys,json,xml.etree.ElementTree as et
import pymupdf as pdf
def build(plan,out):
    d=Path(out)
    d.mkdir(parents=True,exist_ok=False)
    svg=et.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1260',height='680',viewBox='0 0 1260 680')
    def add(tag,**a):return et.SubElement(svg,tag,{k.replace('_','-'):str(v) for k,v in a.items()})
    def label(x,y,t,n,c='#14344B',key=None):
        if not t or x+sum(1 if ord(i)>255 else .59 for i in t)*n>1244:raise ValueError(t)
        add('text',id=key or f't{x}-{y}',x=x,y=y,fill=c,font_size=n,font_family='sans-serif').text=t
    add('rect',width=1260,height=680,fill='white')
    label(38,60,plan['title'],34)
    palette=['#036f77','#a64114','#4059a3']
    split=plan.get('topology','series')
    if split not in ('series','fork'):raise ValueError('unsupported topology')
    if len(plan['nodes'])!=6 or len(plan['links'])!=(6 if split=='fork' else 5) or len(plan['legend'])!=3:raise ValueError('check node, link and legend counts')
    for i,name in enumerate(plan['legend']):label(40+i*384,115,name,21,palette[i])
    pos=[(40,155),(480,155),(920,155),(920,380),(480,380),(40,380)]
    if split=='fork':pos=[(40,155),(480,155),(40,380),(480,380),(920,380),(920,155)]
    for i,((x,y),(name,note)) in enumerate(zip(pos,plan['nodes'])):
        if len(name)>10 or len(note)>14:raise ValueError('shorten '+name)
        add('rect',id=f'box{i}',x=x,y=y,width=300,height=120,rx=13,fill='#eef4f8',stroke='#98b2ca')
        label(x+18,y+46,name,25,key=f'n{i}')
        label(x+18,y+89,note,18,key=f'port{i}')
    for i,(kind,t) in enumerate(plan['links']):
        if type(kind)!=int or kind not in (0,1,2):raise ValueError('unknown carrier')
        if split=='fork':
            start,end=[(0,1),(0,2),(1,3),(2,3),(3,4),(4,5)][i]
            x,y=pos[start]
            if len(t)>6:raise ValueError('shorten '+t)
            if pos[end][1]==y:
                points=f'M{x+300} {y+60} h137 l-14 -8 m14 8 l-14 8'
                label(x+311,y+46,t,18,palette[kind])
            else:
                v=1 if pos[end][1]>y else -1
                points=f'M{x+150} {y+(120 if v==1 else 0)} v{102*v} l-8 {-13*v} m8 {13*v} l8 {-13*v}'
                label(x+163,334,t,18,palette[kind])
            add('path',id=f'edge-{start}-{end}',d=points,stroke=palette[kind],stroke_width=4,fill='none')
            continue
        x,y=pos[i];c=palette[kind]
        if len(t)>6:raise ValueError(t)
        if i==2:
            a,b=x+150,y+120
            points=f'M{a} {b} v102 l-8 -13 m8 13 l8 -13'
            label(a+14,b+57,t,18,c)
        else:
            v=1 if i<2 else -1
            a,b=x+(300 if v==1 else 0),y+60
            points=f'M{a} {b} h{v*137} l{-v*14} -8 m{v*14} 8 l{-v*14} 8'
            label(a+(11 if v==1 else -129),b-14,t,18,c)
        add('path',id='link'+str(i),d=points,stroke=c,stroke_width=4,fill='none')
    label(40,574,plan['route'],24)
    label(40,636,plan['source'],19)
    et.ElementTree(svg).write(d/'figure.svg',encoding='utf8')
    with pdf.open(d/'figure.svg') as f:
        (d/'figure.pdf').write_bytes(f.convert_to_pdf())
    with pdf.open(d/'figure.pdf') as f:f[0].get_pixmap(matrix=pdf.Matrix(1.5,1.5)).save(d/'figure.png')
    (d/'chain.json').write_text(json.dumps(plan,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':build(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')),sys.argv[2])
