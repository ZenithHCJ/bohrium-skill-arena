"""Convert reviewed source fields without inferring missing scientific facts."""
from pathlib import Path
import json, csv, re
def require(ok,msg):
    if not ok:raise ValueError(msg)
ALIASES={'标题': 'title', '来源': 'source', '论文': 'paper', '目录': 'folder', '页面': 'slides', '模板': 'template', '总时长': 'seconds', '预留问答': 'reserve', '目标': 'goal', '听众': 'audience'}
def ingest(a,log):
    for zh,key in ALIASES.items():
        if zh in a:
            require(key not in a,'duplicate field '+key)
            a[key]=a.pop(zh)
            log['repairs'].append(['field',zh,key])
    from timing import profile
    profile(a)
    pages=[]
    for row in a.get('slides',[]):
        if isinstance(row,dict):
            def get(key,zh,default=None):
                require(not(key in row and zh in row),'duplicate slide field '+key)
                return row.get(key,row.get(zh,default))
            keys={'title','标题','body','要点','source','来源','notes','讲稿','role','角色','clip','transition','qa','weight','table','chart','image','caption','layout'}
            require(not set(row)-keys,'unknown slide fields '+str(set(row)-keys))
            body=get('body','要点')
            if isinstance(body,str):body=[x.strip() for x in body.splitlines() if x.strip()]
            row=[get('role','角色','论点'),get('title','标题'),body,get('source','来源',a.get('source')),get('notes','讲稿'),{x:row[x] for x in ('clip','transition','qa','weight','table','chart','image','caption','layout') if x in row}]
        require(all(isinstance(row[i],str) and row[i].strip() for i in [0,1,3,4]),'need role, title, source and notes on each page')
        pages.append(row)
    require(pages,'provide slides')
    a['slides']=pages
    for key in ('seconds','reserve'):
        v=a.get(key,0)
        if isinstance(v,str):
            require(re.fullmatch(r'\d+:[0-5]\d',v),'use integer seconds or m:ss')
            m,s=v.split(':');a[key]=60*int(m)+int(s)
