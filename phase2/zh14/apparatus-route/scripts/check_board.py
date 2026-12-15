"""Check a board's live geometry and content against the reviewed source plan."""
from pathlib import Path
import xml.etree.ElementTree as ET
import math,hashlib,json
from native import inspect

def check(folder,source):
    from board import parse,marks,part,stencil
    folder=Path(folder)
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    title,cols,nodes,edges,notes,changes=parse((folder/'board.txt').read_text('utf8'))
    r=json.loads((folder/'result.json').read_text('utf8'))
    need(r['sources'][0]['sha256']==hashlib.sha256(Path(source).read_bytes()).hexdigest(),'Source changed')
    def index(ext):
        items=[z for z in ET.parse(folder/('figure.'+ext)).iter() if z.get('id')]
        byid={z.get('id'):z for z in items}
        need(len(items)==len(byid),'Duplicate ID')
        return byid
    svg,mx=index('svg'),index('drawio')
    def coords(el):return [tuple(map(float,z.split(','))) for z in el.get('points').split()]
    def same(a,b):return len(a)==len(b) and all(math.dist(p,q)<.01 for p,q in zip(a,b))
    def squash(t):return ''.join(t.split())
    need(title==svg['board-title'].text,'Title')
    for k,t in svg.items():
        if t.tag.endswith('}text'):need(mx[k].get('value')==t.text,'Text '+k)
    records={z['id']:z for z in r['nodes']}
    need(records.keys()==nodes.keys() and len(records)==len(r['nodes']),'Node count')
    for k,obj in nodes.items():
        need(all(records[k][f]==val for f,val in obj.items()),'Stale record '+k)
        x,y,w,h=records[k]['bounds']
        g=mx[k].find('mxGeometry')
        need(all(abs(float(g.get(dim))-v)<.01 for dim,v in zip(['x','y','width','height'],[x,y,w,h])),'Moved node '+k)
        words=svg[k].findall('{*}text')
        detail=''.join(obj['details'])
        if obj['symbol']=='table':detail=detail.replace('/','')
        need(squash(''.join(t.text for t in words))==squash(obj['label']+detail),'Text mismatch '+k)
        need(all(mx[t.get('id')].get('parent')==k for t in words),'Detached text '+k)
        symbol=obj['symbol']
        if part(symbol):
            lines=svg[k].findall('{*}polyline')
            traces=marks(symbol)
            need(len(lines)==len(traces) and all(same(coords(line),[(x+13+u,y+h/2-32+v) for u,v in trace]) for line,trace in zip(lines,traces)),'Wrong part '+k)
            need(mx[k+'-part'].get('parent')==k and 'shape='+stencil(symbol)+';' in mx[k+'-part'].get('style'),'Wrong stencil '+k)
    need({k for k,v in mx.items() if v.get('edge')=='1'}=={e['id'] for e in edges} and len(r['edges'])==len(edges),'Edge count')
    for e,entry in zip(edges,r['edges']):
        k=e['id']
        need(all(entry[f]==val for f,val in e.items()),'Stale link '+k)
        pts=entry['points']
        style=dict(item.split('=',1) for item in mx[k].get('style').split(';') if '=' in item)
        need(style.get('endArrow')=='block' and same(coords(svg[k].find('{*}polyline')),pts),'Path '+k)
        need(same([(float(t.get('x')),float(t.get('y'))) for t in mx[k].findall('.//mxPoint')],pts[1:-1]),'Bend '+k)
        for role,prefix,p in [('source','exit',pts[0]),('target','entry',pts[-1])]:
            x,y,w,h=records[e[role]]['bounds']
            want=(x+w*float(style[prefix+'X']),y+h*float(style[prefix+'Y']))
            need(mx[k].get(role)==e[role] and math.dist(p,want)<.01,'Binding '+k)
        if e['kind'] not in ('stack','next'):
            need(mx[k+'-tag'].get('parent')==k and svg[k+'-tag'].text==e['kind'],'Outcome '+k)
        need(math.dist(coords(svg[k].find('{*}polygon'))[0],pts[-1])<.01,'Arrow tip '+k)
    return inspect(folder)

if __name__=='__main__':
    import sys
    print(check(*sys.argv[1:]))
