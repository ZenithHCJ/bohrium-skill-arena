"""Read-only preflight for compact-plan deliveries. Reject stale figures and incomplete manifests."""
from pathlib import Path
import hashlib,json,sys
from check_optics import check
from flow import audit
from optics import require

def read(p):
    return Path(p).read_text('utf-8-sig')

def validate(case,source,plan,work,dest):
    work,dest=Path(work),Path(dest)
    task=json.loads(read(case))
    r=json.loads(read(dest/'result.json'))
    require(r['case_id']==task['case_id'],'case_id mismatch')
    contract=task['output_contract']
    if isinstance(contract,dict):
        keys=contract.get('required',contract.get('required_fields',list(contract.get('properties',contract))))
    else:keys=contract
    require(isinstance(keys,list) and all(isinstance(x,str) for x in keys),'Inspect custom output contract manually')
    require(set(keys)<=r.keys(),'Missing fields '+str(set(keys)-r.keys()))
    warnings=check(work,source,plan)
    ev=json.loads(read(work/'evidence.json'))
    audit(ev)
    for ext in ('svg','drawio','pdf','png'):
        file='figure.'+ext
        require((work/file).read_bytes()==(dest/file).read_bytes(),'Stale export '+file)
    if isinstance(r.get('artifacts'),list) and all(isinstance(x,str) for x in r['artifacts']):
        for name in r['artifacts']:
            path=(dest/name).resolve()
            require(path.is_relative_to(dest.resolve()) and path.is_file(),'Bad artifact '+name)
    if isinstance(r.get('sources'),list):
        for item in r['sources']:
            if isinstance(item,dict) and item.get('file')==Path(source).name and 'sha256' in item:
                require(item['sha256']==ev['sha256'],'Source digest mismatch')
    for key,fields in [('nodes',['label','region']),('edges',['source','target','kind','region'])]:
        items=r.get(key)
        if isinstance(items,list) and all(isinstance(x,dict) and 'id' in x for x in items):
            require(len(items)==len(ev[key]) and {v['id'] for v in items}==set(ev[key]),'Inventory mismatch '+key)
            for v in items:
                require(all(v.get(f)==ev[key][v['id']][f] for f in fields),'Stale record '+v['id'])
    if r.get('status')=='partial':warnings.append('Partial draft: review missing or uncertain information')
    return warnings
if __name__=='__main__':print(validate(*sys.argv[1:]))
