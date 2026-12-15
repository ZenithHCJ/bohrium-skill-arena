"""Compare native panels.py connectors with reviewed relation records."""
from pathlib import Path
from xml.etree import ElementTree as ET
import math,re,json,sys


def check_action(kind,action):
    """Only classify explicit, standalone terms. Free-form clauses need review."""
    pairs={
        'activation':'activate activates activation activated 激活',
        'inhibition':'inhibit inhibits inhibition suppress suppresses repress represses 抑制',
        'binding':'bind binds binding 结合',
        'modification':'modify modifies modification 修饰',
        'transport':'transport transports translocation 转运',
        'release':'release releases 释放',
        'retention':'retain retains retention 滞留',
    }
    word=action.strip().casefold().rstrip('.。')
    if not word:raise ValueError('Missing action')
    for meaning,terms in pairs.items():
        if word in terms.split() and kind!=meaning:
            raise ValueError('Review action and marker: '+action+' / '+kind)


def verify(folder,ledger=None):
    folder=Path(folder)
    model=json.loads((folder/'evidence.json').read_text(encoding='utf-8-sig'))
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    if ledger:
        reviewed=json.loads(Path(ledger).read_text(encoding='utf-8-sig'))
        for field in ('case_id','sources','nodes','edges','zones','edit_history'):
            need(model.get(field)==reviewed.get(field),'Changed reviewed records: '+field)
    sources={s['id']:s for s in model['sources']}
    for record in model['nodes']+model['edges']:
        ref=record['evidence']
        src=sources[ref['source']]
        rows=src['text'].splitlines()
        n=ref['section']
        prefix=f"{src['file']} line {n}"
        loc=ref.get('locator','')
        need(loc==prefix or loc.startswith(prefix+' '),'Source locator '+record['id'])
        need(type(n)==int and 1<=n<=len(rows) and ref['quote'].strip() and
             ref['quote'] in rows[n-1],'Source passage '+record['id'])
    def index(ext):
        entries=[a for a in ET.parse(folder/('figure.'+ext)).iter() if a.get('id')]
        ids={a.get('id'):a for a in entries}
        need(len(ids)==len(entries),'Duplicate ID')
        return ids
    cells,svg=index('drawio'),index('svg')
    def points(key):
        el=svg[key]
        path=el.find('{*}path')
        need(not el.get('transform') and not path.get('transform'),'Unexpected transform '+key)
        nums=list(map(float,re.findall(r'-?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:e[+-]?\d+)?',path.get('d'))))
        return list(zip(nums[::2],nums[1::2]))
    def same(a,b):
        return len(a)==len(b) and all(math.dist(x,y)<.02 for x,y in zip(a,b))
    from panel_review import verify_nodes
    verify_nodes(folder,model,cells,svg,points)
    ends=dict(binding='none',inhibition='none',modification='diamond',sequence='open',
              transport='open',activation='block',effect='block',release='block',retention='block')
    for edge in model['edges']:
        key=edge['id']
        kind=edge['kind']
        check_action(kind,edge['action'])
        cell=cells[key]
        need(cell.get('edge')=='1' and cell.get('source')==edge['from'] and cell.get('target')==edge['to'],'Endpoints '+key)
        style=dict(v.split('=',1) for v in cell.get('style').split(';') if '=' in v)
        need(style['endArrow']==ends[kind],'Arrow type '+key)
        pending=edge['certainty']=='proposed'
        shaft=svg[key].find('{*}path').get('style','')
        need((style['dashed']=='1')==pending==('stroke-dasharray' in shaft),'Certainty '+key)
        pts=edge['route']
        for port,node,pos in [('exit',edge['from'],pts[0]),('entry',edge['to'],pts[-1])]:
            geo=cells[node].find('mxGeometry')
            loc=[float(geo.get(a))+float(geo.get(b))*float(style[port+a.upper()]) for a,b in [('x','width'),('y','height')]]
            need(math.dist(pos,loc)<.02,'Port '+key)
        bends=[(float(p.get('x')),float(p.get('y'))) for p in cell.findall('./mxGeometry/Array/mxPoint')]
        need(same(bends,pts[1:-1]),'Route '+key)
        (u,v),(x,y)=pts[-2:]
        dist=math.hypot(x-u,y-v)
        dx,dy=(x-u)/dist,(y-v)/dist
        def pt(l,r):return (x-dx*l+dy*r,y-dy*l-dx*r)
        need(same(points(key),pts[:-1]+[pt(0 if kind=='binding' else 2,0)]),'SVG shaft '+key)
        bar=cells.get(key+'-bar')
        need((bar is not None)==(kind=='inhibition'),'Inhibition bar '+key)
        if bar is not None:
            g=bar.find('mxGeometry')
            need(bar.get('parent')==key and g.get('x')=='1' and g.get('relative')=='1'
                 and (float(g.get('width')),float(g.get('height')))==((3,22) if dx else (22,3)),'Bar attachment '+key)
            offset=g.find("mxPoint[@as='offset']")
            need(float(g.get('y','0'))==0 and offset is not None and
                 math.dist([float(offset.get('x')),float(offset.get('y'))],
                           [-float(g.get('width'))/2-2*dx,-float(g.get('height'))/2-2*dy])<.01,
                 'Bar displacement '+key)
        if kind=='binding':
            need(key+'-tip' not in svg,'Binding direction '+key)
            continue
        if kind=='inhibition':expected=[pt(2,11),pt(2,-11)]
        elif ends[kind]=='open':expected=[pt(13,7),(x,y),pt(13,-7)]
        elif kind=='modification':expected=[(x,y),pt(9,6),pt(18,0),pt(9,-6)]
        else:expected=[(x,y),pt(15,8),pt(15,-8)]
        need(same(points(key+'-tip'),expected),'SVG marker '+key)
    return len(model['edges'])


if __name__=='__main__':print(verify(*sys.argv[1:]),'relations checked')
