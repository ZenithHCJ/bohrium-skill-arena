"""Convert reviewed source fields without inferring missing scientific facts."""
from pathlib import Path
import json, csv, re
def require(ok,msg):
    if not ok:raise ValueError(msg)
ALIASES={'标题': 'title', '来源': 'source', '论文': 'paper', '目录': 'folder', '原稿': 'input', '模板': 'template', '版式': 'layout'}
def ingest(a,log):
    for zh,key in ALIASES.items():
        if zh in a:
            require(key not in a,'duplicate field '+key)
            a[key]=a.pop(zh)
            log['repairs'].append(['field',zh,key])
    if 'folder' in a and 'template' not in a:
        matches=[p for p in Path(a['folder']).glob('*.pptx') if not p.name.startswith('~$') and re.search('target|template|模板|母版',p.stem,re.I)]
        require(len(matches)==1,'ambiguous template: name it explicitly')
        a['template']=str(matches[0]);log['repairs'].append(['template',matches[0].name])
    if isinstance(a.get('layout'),str):a['layout']=a['layout'].strip()
