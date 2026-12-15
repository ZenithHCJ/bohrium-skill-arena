"""Reposition a native component and regenerate only its incident routing decisions."""
import sys,copy
from pathlib import Path
import route


def move(original,source,dest,key,x,y):
    original,source,dest=map(Path,(original,source,dest))
    old=route.load(original/'scene.json')
    from verify import check
    check(original,old,source,vectors_only=True)
    plan=route.prepare(old,source)
    new=copy.deepcopy(old)
    nodes={n['id']:n for n in new['nodes']}
    n=nodes[key]
    before=[n['x'],n['y']]
    route.need(before!=[x,y],'Position unchanged')
    n.update(x=x,y=y)
    affected=[]
    for e in new['edges']:
        k=e['id']
        if key in (e['src'],e['dst']):
            affected.append(k)
            e.pop('via',None)
            for name,field in [('out','exit'),('in','entry')]:
                u,v=plan['paths'][k][field]
                side='L' if u==0 else 'R' if u==1 else 'T' if v==0 else 'B'
                e.setdefault(name,side+str(v if side in 'LR' else u))
        else:
            e['via']=plan['paths'][k]['points'][1:-1]
    nextplan=route.prepare(new,source)
    for k,path in plan['paths'].items():
        updated=nextplan['paths'][k]
        route.need(all(path[p]==updated[p] for p in ['exit','entry']),'Port drift '+k)
        if k not in affected:
            route.need(updated==path,'Unrelated path changed '+k)
    route.render(new,source,dest)
    names=['figure.svg','figure.drawio','scene.json']
    diff=dict(arguments=['move.py','BUNDLE','SOURCE','NEW_DIR',key,str(x),str(y)],id=key,before=before,after=[x,y],affected=affected,
              routes={k:{'before':plan['paths'][k],'after':nextplan['paths'][k]} for k in affected},
              original={f:route.digest(original/f) for f in names},
              revised={f:route.digest(dest/f) for f in names},
              crossings=nextplan['crossings'])
    route.dump(dest/'changes.json',diff)
    return diff


if __name__=='__main__':
    _,folder,source,out,key,x,y=sys.argv
    print(move(folder,source,out,key,float(x),float(y))['affected'])
