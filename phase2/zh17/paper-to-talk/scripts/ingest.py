"""Convert reviewed source fields without inferring missing scientific facts."""
from pathlib import Path
import json, csv, re
def require(ok,msg):
    if not ok:raise ValueError(msg)
ALIASES={'标题': 'title', '来源': 'source', '论文': 'paper', '目录': 'folder', '页面': 'slides', '模板': 'template'}
def ingest(a,log):
    for zh,key in ALIASES.items():
        if zh in a:
            require(key not in a,'duplicate field '+key)
            a[key]=a.pop(zh)
            log['repairs'].append(['field',zh,key])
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
        if not a.get('strict') and len(row)>=5 and (row[2] is None or row[2]==[] or row[2]==''):
            i=len(pages)+1
            refs=log.get('citations',[])
            ref=refs[i-1] if i<=len(refs) else {}
            quote=' '.join(ref.get('quote','').split())
            row[2]=[]
            if ref.get('verified') and ref.get('passage_verified') and 1<=len(quote)<=160:
                row[2]=[f"原文（第 {ref['page']} 页）  {quote}"]
                log['repairs'].append(['verified excerpt for empty body',i,ref['page'],quote])
                log['review'].append(f'第 {i} 页以已核验引文补空正文，请确认是否需增加解读。')
        if not a.get('strict') and len(row)>=5 and not (row[4] or '').strip() and isinstance(row[2],list) and row[2]:
            row[4]=' '.join(row[2])
            log['repairs'].append(['notes from supplied body',len(pages)+1])
            log['review'].append('Rehearse draft notes on slide '+str(len(pages)+1))
        require(all(isinstance(row[i],str) and row[i].strip() for i in [0,1,3,4]),'need role, title, source and notes on each page')
        pages.append(row)
    require(pages,'provide slides')
    a['slides']=pages
