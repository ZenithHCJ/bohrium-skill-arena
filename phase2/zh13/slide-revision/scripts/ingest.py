"""Convert reviewed source fields without inferring missing scientific facts."""
from pathlib import Path
import json, csv, re
def require(ok,msg):
    if not ok:raise ValueError(msg)
ALIASES={'标题': 'title', '来源': 'source', '论文': 'paper', '目录': 'folder', '原稿': 'input', '替换': 'replacements'}
def ingest(a,log):
    for zh,key in ALIASES.items():
        if zh in a:
            require(key not in a,'duplicate field '+key)
            a[key]=a.pop(zh)
            log['repairs'].append(['field',zh,key])
    if 'replacements' in a:
        import deck
        require('patches' not in a and 'input' in a,'specify input and only one edit mode')
        src=deck.load(a['input']);by_page={}
        for item in a['replacements']:
            require(len(item) in (2,3) and all(isinstance(v,str) and v.strip() for v in item[:2]),'expected old,new[,page]')
            old,new=item[:2];hits=[]
            for n,s in enumerate(src.slides,1):
                if len(item)==3 and item[2]!=n:continue
                for x in s.shapes:
                    if x.has_text_frame:hits.extend([(n,x.shape_id)]*x.text.count(old))
            require(len(hits)==1,'missing or ambiguous target: specify page or more context')
            n,idx=hits[0]
            by_page.setdefault(n,[]).append(dict(id=idx,old=old,new=new,span=True))
        a['patches']=[dict(page=n,edits=e) for n,e in by_page.items()]
