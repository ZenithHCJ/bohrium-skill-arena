"""Convert reviewed source fields without inferring missing scientific facts."""
from pathlib import Path
import json, csv, re
def require(ok,msg):
    if not ok:raise ValueError(msg)
ALIASES={'标题': 'title', '来源': 'source', '论文': 'paper', '目录': 'folder', '数据表': 'data_file', '研究问题': 'question', '方法': 'method', '条件': 'condition', '结果': 'result', '范围': 'limit'}
def ingest(a,log):
    for zh,key in ALIASES.items():
        if zh in a:
            require(key not in a,'duplicate field '+key)
            a[key]=a.pop(zh)
            log['repairs'].append(['field',zh,key])
    if 'data_file' in a:
        require('values' not in a and 'value_sources' not in a,'choose table or values')
        file=Path(a['data_file'])
        with file.open(encoding='utf-8-sig',newline='') as fp:
            rows=list(csv.DictReader(fp,delimiter='\t' if file.suffix.lower()=='.tsv' else ','))
        require(rows and all(all((r.get(c) or '').strip() for c in ['组别','数值','单位','出处']) for r in rows),'expected 组别,数值,单位,出处')
        units={r['单位'].strip() for r in rows}
        require(len(units)==1 and a.get('unit',next(iter(units))) in units,'mixed units: separate panels or convert explicitly')
        a.update(values=[[r['组别'].strip(),r['数值'].strip()] for r in rows],unit=units.pop(),value_sources=[r['出处'] for r in rows])
        import hashlib
        log['sources']['data_file']=dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest())
