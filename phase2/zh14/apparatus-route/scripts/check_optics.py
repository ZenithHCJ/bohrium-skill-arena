"""Check native optical exports against reviewed node and path evidence."""
from pathlib import Path
import re,json,sys,hashlib,math
import xml.etree.ElementTree as ET
import pymupdf as pdf
import symbols

def check(folder,source,plan=None):
    folder=Path(folder)
    ev=json.loads((folder/'evidence.json').read_text(encoding='utf-8'))
    def need(test,msg):
        if not test:raise ValueError(msg)
    need(hashlib.sha256(Path(source).read_bytes()).hexdigest()==ev['sha256'],'Wrong source')
    warnings=list(ev['warnings'])
    if plan is not None:
        from optics import parse
        data=Path(plan).read_bytes()
        need(hashlib.sha256(data).hexdigest()==ev['plan_sha256'],'Plan changed')
        title,nodes,chains,notes,tags,palette=parse(data.decode('utf-8-sig'))
        need(title==ev['title'] and notes==ev['notes'] and set(nodes)==set(ev['nodes']),'Plan inventory')
        for k,n in nodes.items():
            need(all(n[f]==ev['nodes'][k][f] for f in ('region','symbol','label')) and n['details']==ev['nodes'][k].get('details',[]),'Plan node '+k)
        expected=[]
        for kind,seq,region in chains:
            names=[k for k in seq if k in nodes]
            expected.extend((a,b,kind,region,palette[kind]) for a,b in zip(names,names[1:]))
        need(expected==[(e['source'],e['target'],e['kind'],e['region'],e['color']) for e in ev['edges'].values()],'Plan paths')
        need([(s,r) for _,_,s,r in tags]==[(t['label'],t['region']) for t in ev['tags'].values()],'Plan annotations')
    if Path(source).suffix.lower()=='.pdf':
        with pdf.open(source) as original:pages=len(original)
        missing=set()
        for group in ['nodes','edges','tags']:
            for key,obj in ev[group].items():
                region=obj['region']
                refs=re.findall(r'(?i)(?:\b(?:pages?|pp?)\.?\s*|第\s*)(\d+)(?:\s*[-–—]\s*(\d+))?',region)
                if not refs:missing.add(region)
                for lo,hi in refs:
                    need(1<=int(lo)<=int(hi or lo)<=pages,'Page outside source '+key)
        if missing:warnings.append('Review unnumbered source regions: '+str(len(missing)))
    def index(ext):
        root=ET.parse(folder/('figure.'+ext)).getroot()
        for el in root.iter():
            css=''.join(el.get('style','').lower().split())
            if ext=='svg':
                need(not any(k in el.attrib for k in ('transform','clip-path','mask','filter','style')),'Unexpected SVG transform or style')
                need(el.get('display')!='none' and el.get('visibility','visible')=='visible','Hidden SVG')
                need(all(float(el.get(k,'1'))==1 for k in ('opacity','fill-opacity','stroke-opacity')),'Transparent SVG')
            else:
                need(el.get('visible','1')=='1' and not re.search(r'(?:^|;)(?:opacity|textopacity|strokeopacity|fillopacity)=0(?:[.]0+)?(?:;|$)',css),'Hidden draw.io cell')
        elements=[e for e in root.iter() if e.get('id')]
        ids={e.get('id'):e for e in elements}
        need(len(ids)==len(elements),'Repeated ID')
        return ids
    svg=index('svg');mx=index('drawio')
    def same(a,b):return len(a)==len(b) and all(math.dist(p,q)<.01 for p,q in zip(a,b))
    def coords(tag):return [tuple(map(float,p.split(','))) for p in tag.get('points').split()]
    def style(k):return dict(t.split('=',1) for t in mx[k].get('style').split(';') if '=' in t)
    need({k for k,v in mx.items() if v.get('edge')=='1'}==set(ev['edges']),'Edge inventory')
    required=set(ev['nodes'])|set(ev['edges'])|set(ev['anchors'])
    need(required<=set(svg) and required<=set(mx),'Missing native object')
    w,h=ev['size']
    need({k for k,el in svg.items() if el.tag.endswith('}text')}==set(ev['anchors']),'Text inventory')
    for k,a in ev['anchors'].items():
        t=svg[k]
        x,y=a['x'],a['y']
        need(t.text==mx[k].get('value')==a['text'] and mx[k].get('parent')==a['parent'],'Text '+k)
        need(math.dist((float(t.get('x')),float(t.get('y'))),(x,a['baseline']))<.02 and
             float(t.get('font-size'))==a['size'] and t.get('text-anchor')=='middle','SVG label position '+k)
        need(a['width']/2<=x<=w-a['width']/2 and a['size']/2<=y<=h-a['size']/2,'Outside page '+k)
        g=mx[k].find('mxGeometry')
        if a['parent'] in ev['edges']:
            pts=ev['edges'][a['parent']]['points']
            first=math.dist(pts[0],pts[1])
            length=sum(math.dist(u,v) for u,v in zip(pts,pts[1:]))
            need(ev['tags'][k]['edge']==a['parent'] and g.get('relative')=='1' and abs(float(g.get('x'))+1-first/length)<.0001 and float(g.get('y'))==0,'Edge label '+k)
            offset=g.find("mxPoint[@as='offset']")
            pos=[(u+v)/2+float(offset.get(dim)) for u,v,dim in zip(pts[0],pts[1],'xy')]
            need(math.dist(pos,(x,y))<.02,'Edge label offset '+k)
            continue
        center=[float(g.get(v))+float(g.get(z))/2 for v,z in [('x','width'),('y','height')]]
        if a['parent']!='1':
            parent=mx[a['parent']].find('mxGeometry')
            center=[n+float(parent.get(v)) for n,v in zip(center,'xy')]
        need(math.dist(center,(x,y))<.02,'draw.io label position '+k)
    for k,n in ev['nodes'].items():
        x,y=n['x'],n['y']
        geom=mx[k].find('mxGeometry')
        need(n['region'] and same([(float(geom.get('x'))+22,float(geom.get('y'))+22)],[(x,y)]),'Location '+k)
        need(style(k)['shape']==symbols.stencil(n['symbol']),'Symbol '+k)
        marks=svg[k].findall('{*}polyline')
        glyph=symbols.glyph(n['symbol'])
        need(len(marks)==len(glyph) and all(same(coords(m),[(x+i-20,y+j-20) for i,j in pts]) for m,pts in zip(marks,glyph)),'SVG symbol '+k)
        t=n['label_id']
        for i,part in enumerate(n.get('details',[]),1):
            z=k+'-line'+str(i)
            need(mx[z].get('parent')==k and mx[z].get('value')==svg[z].text==part,'Detail '+k)
        need(mx[t].get('parent')==k and mx[t].get('value')==svg[t].text==n['label'],'Label '+k)
    for k,t in ev.get('tags',{}).items():
        need(t['region'] and t['label']==svg[k].text==mx[k].get('value'),'Tag '+k)
    kinds={e['kind']:e['color'] for e in ev['edges'].values()}
    for i,(kind,c) in enumerate(kinds.items()):
        key='key-'+kind
        mark=svg[key].find('{*}polyline')
        legend=style(key)
        x=(i+.5)*w/len(kinds)
        need(svg['legend-'+kind].text==kind and mark.get('stroke')==c==legend['strokeColor'],'Legend '+kind)
        need(same(coords(mark),[(x-25,h-39),(x+25,h-39)]),'Legend position '+kind)
        need((mark.get('stroke-dasharray') is not None)==(legend.get('dashed')=='1')==(kind in ('control','data')),'Legend dash '+kind)
    for k,e in ev['edges'].items():
        pts=e['points'];s=style(k)
        shaft=svg[k].find('{*}polyline')
        need(shaft.get('stroke')==s['strokeColor']==e['color'] and (shaft.get('stroke-dasharray') is not None)==(s['dashed']=='1')==(e['kind'] in ('control','data')),'Style '+k)
        head=svg[k].find('{*}polygon')
        need(head is not None and head.get('fill')==head.get('stroke')==e['color'],'Arrow color '+k)
        need(e['region'] and s['endArrow']=='block' and same(coords(svg[k].find('{*}polyline')),pts),'Path '+k)
        need(same([(float(p.get('x')),float(p.get('y'))) for p in mx[k].findall('.//mxPoint')],pts[1:-1]),'Bends '+k)
        for role,port,pt in [('source','exit',pts[0]),('target','entry',pts[-1])]:
            need(mx[k].get(role)==e[role],'Binding '+k)
            node=ev['nodes'][e[role]]
            anchor=[node[t.lower()]+44*(float(s[port+t])-.5) for t in 'XY']
            need(math.dist(anchor,pt)<.01,'Port '+k)
        u,v=pts[-2];x,y=pts[-1];r=math.hypot(x-u,y-v);dx=(x-u)/r;dy=(y-v)/r
        need(same(coords(svg[k].find('{*}polygon')),[(x,y),(x-10*dx+4*dy,y-10*dy-4*dx),(x-10*dx-4*dy,y-10*dy+4*dx)]),'Arrow '+k)
    for i,c in enumerate(ev.get('crossings',[]),1):
        gap=svg['gap-'+str(i)].find('{*}polyline')
        x,y=c['at']
        need(gap.get('stroke')=='#FFFFFF' and same(coords(gap),[(x-4,y),(x+4,y)]),'Gap location')
    with pdf.open(folder/'figure.pdf') as doc:
        need(len(doc)==1 and not doc[0].get_images() and doc[0].get_drawings(),'Expected vector PDF')
        page=doc[0]
        need(math.dist((page.rect.width,page.rect.height),(w,h))<.05,'PDF canvas mismatch')
        fonts=page.get_fonts()
        need(fonts and all(doc.extract_font(f[0])[3] for f in fonts),'Unembedded PDF font')
        spans=[s for b in page.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
        for k,a in ev['anchors'].items():
            pt=(a['x']-a['width']/2,a['baseline'])
            need(any(math.dist(s['origin'],pt)<.2 and ''.join(a['text'].split())==''.join(s['text'].split()) for s in spans),'PDF text or position '+k)
        pix=doc[0].get_pixmap(matrix=pdf.Matrix(2,2))
        need(hashlib.sha256(pix.samples_mv).hexdigest()==ev['render_sha256'],'Rendered page changed')
        need(pix.digest==pdf.Pixmap(str(folder/'figure.png')).digest,'Preview mismatch')
    return warnings

if __name__=='__main__':print(check(*sys.argv[1:]))
