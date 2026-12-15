"""Read back compact renderer output. Does not infer scientific claims."""
from xml.etree import ElementTree as E
import pymupdf as pdf
def verify(a,d,mode,log):
    def check(b,msg):
        if not b:raise ValueError(msg)
    root=E.parse(d/'figure.svg').getroot()
    ids={e.get('id'):e for e in root.iter() if e.get('id')}
    check(len(ids)==len([e for e in root.iter() if e.get('id')]),'duplicate identifier')
    def label(k,t):check(ids[k].text==str(t).strip(),k+' label mismatch')
    label('title',a['title']);label('source',a['source'])
    if mode=='apparatus':
        def point(e):return [tuple(map(float,p.split(','))) for p in e.get('points').split()]
        def on(p,b):
            x,y,w,h=[float(b.get(k)) for k in ['x','y','width','height']]
            u,v=p
            return x-.05<=u<=x+w+.05 and y-.05<=v<=y+h+.05 and min(abs(u-x),abs(u-x-w),abs(v-y),abs(v-y-h))<.05
        for i,t in enumerate(a['nodes'],1):
            name,_,suffix=t.partition('/')
            label('name'+str(i),name)
            if suffix:label('port'+str(i),suffix)
        label('route',a['route'])
        for i,t in enumerate(a['legend']):label('legend'+str(i),t)
        check(len(root.findall('{*}polyline'))==len(a['edges']),'extra or missing edge')
        for i,j,k in a['edges']:
            tag=f'e{i}-{j}'
            e=ids[tag];arr=ids[tag+'-tip'];p=point(e);tip=point(arr)
            check(on(p[0],ids['node'+str(i)]) and on(p[-1],ids['node'+str(j)]),'wrong port '+tag)
            check(tip[0]==p[-1] and all(sum((u-v)*(u-z) for u,v,z in zip(p[-1],p[-2],b))>0 for b in tip[1:]),'reversed arrow '+tag)
            check(e.get('stroke')==arr.get('fill')==ids['legend'+str(k-1)].get('fill'),'carrier mismatch '+tag)
        log['checks']+=['node labels and edge endpoints','arrow direction and legend colors','orthogonal overlap scan']
    else:
        label('unit',a['unit']);label('result',a['result']);label('condition',a['condition'])
        vals=[float(v) for _,v in a['values']]
        lo=min(0,*vals);hi=max(0,*vals);span=hi-lo or 1
        zero=float(ids['baseline'].get('x'))
        for i,(key,raw) in enumerate(a['values']):
            label('label'+str(i),key);label('value'+str(i),raw)
            b=ids['bar'+str(i)]
            left=float(b.get('x'));right=left+float(b.get('width'))
            end=zero+328*float(raw)/span
            check(abs(left-min(end,zero))<.05 and abs(right-max(end,zero))<.05,'bar sign or scale mismatch')
            check(b.get('fill')==('#006B65' if float(raw)>=0 else '#AF491B'),'sign color mismatch')
        log['checks']+=['displayed numbers, labels, units, bar signs, zero baseline and common scale']
    with pdf.open(d/'figure.pdf') as doc:
        check(len(doc)==1 and doc[0].get_pixmap(matrix=pdf.Matrix(1.5,1.5)).digest==pdf.Pixmap(str(d/'figure.png')).digest,'PNG and PDF disagree')
    log['checks'].append('PDF and PNG pixels')
    log['review'].append('Inspect glyphs and compare source meaning with the figure.')
