"""Convert reviewed source fields without inferring missing scientific facts."""
from pathlib import Path
import json, csv, re
def require(ok,msg):
    if not ok:raise ValueError(msg)
ALIASES={'标题': 'title', '来源': 'source', '论文': 'paper', '目录': 'folder', '连线': 'wiring', '排列': 'placement', '路线': 'route'}
def ingest(a,log):
    for zh,key in ALIASES.items():
        if zh in a:
            require(key not in a,'duplicate field '+key)
            a[key]=a.pop(zh)
            log['repairs'].append(['field',zh,key])
    if 'wiring' in a:
        require(not any(k in a for k in ['edges','nodes','legend','carriers']),'choose wiring or numbered graph')
        rows=a['wiring'];nodes=[];legend=[];edges=[]
        for row in rows:
            require(isinstance(row,list) and len(row)==3 and all(isinstance(x,str) and x.strip() for x in row),'wiring expects [from,to,carrier]')
            u,v,c=[x.strip() for x in row]
            for node in (u,v):
                if node not in nodes:nodes.append(node)
            if c not in legend:legend.append(c)
            edges.append([nodes.index(u)+1,nodes.index(v)+1,legend.index(c)+1])
        a.update(nodes=nodes,legend=legend,edges=edges)
    if 'placement' in a:
        require('order' not in a and sorted(a['placement'])==sorted(a['nodes']) and len(set(a['nodes']))==len(a['nodes']),'placement needs each unique node once')
        a['order']=[a['nodes'].index(v)+1 for v in a['placement']]

