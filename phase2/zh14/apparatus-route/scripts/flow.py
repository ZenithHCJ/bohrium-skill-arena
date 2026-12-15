"""Build a source-linked schematic or a dependency map. Keep work outside delivery."""
import json,sys
from pathlib import Path
from graphlib import TopologicalSorter
from optics import render,require

def audit(ev):
    nodes=ev['nodes']
    graph=TopologicalSorter()
    branches={k:[] for k in nodes}
    inputs={k:[] for k in nodes}
    seen=set()
    for e in ev['edges'].values():
        a,b,t=e['source'],e['target'],e['kind']
        require((a,b,t) not in seen,'Duplicate link '+a+' '+b)
        seen.add((a,b,t))
        branches[a].append(t)
        inputs[b].append(a)
        if t in ('nextStep','accept','reject','option'):graph.add(b,a)
    list(graph.static_order())
    for k,n in nodes.items():
        kinds=branches[k]
        symbol=n['symbol'].split('_')[0]
        if symbol=='gate':
            require('accept' in kinds and set(kinds)&{'reject','retry'},'Show gate outcomes or use step for unspecified branch: '+k)
            require(len({b for a,b,t in seen if a==k and t in ('accept','reject','retry')})>1,'Distinct gate outcomes required '+k)
        if symbol=='stop':require(not kinds,'Outgoing path at stop '+k)
    return inputs

def build(plan,src,out,case=None,spread=False,bindings=None,type_scale=1):
    out=Path(out)
    require(not out.exists(),'Choose a fresh work folder')
    tmp=out

    warnings=render(plan,src,tmp,spread=spread,bindings=bindings,type_scale=type_scale)
    ev=json.loads((tmp/'evidence.json').read_text('utf8'))
    deps=audit(ev)
    payload=dict(case_id=None,status='partial',sources=[dict(file=ev['source'],sha256=ev['sha256'],annotations=ev['tags'])],
        nodes=[dict(id=k,label=n['label'],symbol=n['symbol'],region=n['region'],incoming=deps[k]) for k,n in ev['nodes'].items()],
        edges=[dict(id=k,**{p:e[p] for p in ('source','target','kind','region')}) for k,e in ev['edges'].items()],
        limitations=ev['notes']+warnings,change_log=[],checks=['geometry, XML endpoints, PDF glyphs and PNG render checked by check_optics'],
        artifacts=['figure.'+ext for ext in ('svg','drawio','pdf','png')])
    for n in payload['nodes']:
        obj=ev['nodes'][n['id']]
        n['center_pt']=[obj['x'],obj['y']]
        if obj.get('details'):n['details']=obj['details']
    for edge in payload['edges']:
        pts=ev['edges'][edge['id']]['points']
        edge.update(source_port_pt=pts[0],target_port_pt=pts[-1])
    if case:
        job=json.loads(Path(case).read_text('utf-8-sig'))
        payload['case_id']=job['case_id']
        print('Adapt draft to contract:',job.get('output_contract'))
    (tmp/'result.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':build(*sys.argv[1:])
