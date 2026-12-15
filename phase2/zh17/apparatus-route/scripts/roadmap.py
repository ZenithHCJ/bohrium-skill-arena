"""Compile a reviewed stage ledger to a compact plan with editable layer positions."""
from collections import defaultdict
from graphlib import TopologicalSorter
from pathlib import Path
import json,sys
from optics import require
from flow import build

def compile_map(data):
    rows=data['stages']
    ids=[r['id'] for r in rows]
    require(len(ids)==len(set(ids)),'Duplicate stage')
    graph=TopologicalSorter()
    incoming=defaultdict(list)
    links=[]
    outcomes=defaultdict(set)
    for row in rows:
        k=row['id']
        graph.add(k)
        for field in ['goal','method','input','output','region','label']:
            require(isinstance(row.get(field),str) and row[field].strip(),k+' missing '+field)
        if row['type']=='gate':require(row.get('criterion'),k+' missing decision criterion')
    for a,b,t,r in data['links']:
        require(a in ids and b in ids and a!=b and r.strip(),'Unknown link or missing region')
        require(t in ('nextStep','accept','reject','retry','option'),'Unknown dependency '+t)
        if t!='retry':
            graph.add(b,a)
            incoming[b].append(a)
        outcomes[a].add(b)
        links.append((a,b,t,r))
    layers=defaultdict(list)
    rank={}
    for k in graph.static_order():
        rank[k]=max((rank[a]+1 for a in incoming[k]),default=0)
        layers[rank[k]].append(k)
    lines=['! '+data['title']]
    show=data.get('display',[])
    require(isinstance(show,list) and set(show)<=set(['input','goal','method','output','criterion']),'Choose stage fields to show')
    tags=[]
    for row in rows:
        k=row['id']
        siblings=layers[rank[k]]
        if len(incoming[k])>1:require(row.get('join') in ['AND','OR'],'Specify AND or OR at '+k)
        if row['type']=='gate':require(len(outcomes[k])>=2,'Gate outcomes need distinct targets')
        x,y=row.get('xy',[rank[k]*(2.3 if show else 1.6),(1.6+.25*len(show))*(siblings.index(k)-(len(siblings)-1)/2)])
        label=(row['join']+' ' if len(incoming[k])>1 else '')+row['label']
        side=':T' if show else ''
        lines.extend(['@ '+row['region'],f"{k} {row['type']}{side} {x} {y} {label}"])
        tags.append('@ '+row['region'])
        for i,field in enumerate(f for f in show if f in row):
            tags.append(f"% {x} {y+.37+.23*i:.4f} {field.title()} · {row[field]}")
    lines.extend(tags)
    for a,b,t,r in links:
        via=data.get('bends',{}).get(a+'>'+b,'')
        lines.extend(['@ '+r,f'{t} {a} {via} {b}'])
    lines.extend('? '+n for n in data.get('limitations',[]))
    require(all('\n' not in s and '\r' not in s for s in lines),'Use single-line labels')
    return '\n'.join(lines)

def run(ledger,src,out,case=None):
    data=json.loads(Path(ledger).read_text('utf-8-sig'))
    p=Path(out).with_suffix('.plan.txt')
    plan=compile_map(data)
    with p.open('x',encoding='utf8') as f:f.write(plan)
    build(p,src,out,case)
    result=Path(out)/'result.json'
    draft=json.loads(result.read_text('utf8'))
    draft['stages']=data['stages']
    result.write_text(json.dumps(draft,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':run(*sys.argv[1:])
