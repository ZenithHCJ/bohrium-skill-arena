"""Verify a requested result against the actual brief, files and generation record."""
import argparse, hashlib, json, sys
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

def read_object(f):
    def pairs(items):
        data=dict(items)
        if len(items)!=len(data):raise ValueError('Duplicate JSON key in '+str(f))
        return data
    def invalid(x):raise ValueError('Invalid number '+x)
    obj=json.loads(Path(f).read_text(encoding='utf-8-sig'),object_pairs_hook=pairs,parse_constant=invalid)
    if not isinstance(obj,dict):raise ValueError('Expected a JSON object in '+str(f))
    return obj

def required(c):
    if isinstance(c,dict):
        for key in ('required','required_fields','fields','properties'):
            if key in c:
                c=c[key];break
    if isinstance(c,dict):c=list(c)
    if not isinstance(c,list):return None
    names=[e.get('name') if isinstance(e,dict) else e for e in c]
    if not names or not all(isinstance(x,str) and x.strip() for x in names):return None
    return list(dict.fromkeys(names))

def inspect_export(f):
    ext=f.suffix.casefold()
    detail={'size':f.stat().st_size}
    if not detail['size']:raise ValueError('Empty export '+f.name)
    with f.open('rb') as h:
        head=h.read(1024)
        h.seek(0)
        digest=hashlib.sha256()
        for block in iter(lambda:h.read(1024*1024),b''):digest.update(block)
    detail['sha256']=digest.hexdigest()
    if ext=='.pptx':
        with ZipFile(f) as z:
            if z.testzip():raise ValueError('Damaged PPTX')
            tree=ET.fromstring(z.read('ppt/presentation.xml'))
            dims=tree.find('{*}sldSz')
            detail['pages']=len(tree.findall('{*}sldIdLst/{*}sldId'))
            if not detail['pages'] or dims is None:raise ValueError('Review PPTX pages and dimensions')
            detail['size_emu']=[int(dims.get(s)) for s in ('cx','cy')]
    elif ext=='.svg':
        if ET.parse(f).getroot().tag.split('}')[-1]!='svg':raise ValueError('Invalid SVG')
    elif ext=='.png' and not head.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Invalid PNG header')
    elif ext=='.pdf':
        if b'%PDF-' not in head:raise ValueError('Invalid PDF header')
        try:import pymupdf as pdf
        except ImportError:return detail
        with pdf.open(f) as doc:
            if not len(doc):raise ValueError('Empty PDF')
            detail.update(pages=len(doc),sizes_pt=[[round(x.rect.width,2),round(x.rect.height,2)] for x in doc])
    return detail

def verify(case,folder,fields=None,record=None):
    task=read_object(case)
    out=Path(folder).resolve(strict=True)
    result=out/'result.json'
    if result.is_symlink():raise ValueError('Supply a plain result file')
    if fields and result.exists():raise FileExistsError('result.json exists. Check it without --fields.')
    data=read_object(fields or result)
    if fields and 'case_id' not in data:data['case_id']=task['case_id']
    errors=[];review=[];checked={}
    keys=required(task.get('output_contract'))
    if keys is None:review.append('Manually review the original contract syntax')
    missing=[k for k in keys or [] if k not in data]
    if missing:errors.append('Missing fields: '+', '.join(missing))
    if 'case_id' not in task or 'case_id' not in data or type(task['case_id'])!=type(data['case_id']) or data['case_id']!=task['case_id']:
        errors.append('case_id differs from input')
    log=read_object(record) if record else {}
    if log.get('case_id') is not None and log['case_id']!=task.get('case_id'):errors.append('Generation record belongs to another case')
    if log.get('pending') or log.get('status') in ('partial','blocked'):
        if str(data.get('status','')).lower() in ('complete','completed','success','ok','passed','done'):
            errors.append('Unresolved generation record conflicts with success status')
        else:review.append('Identify unresolved items and their scope in the delivery')
    known=log.get('sha256',log.get('artifacts',{}))
    known={s.replace('\\','/'):v for s,v in known.items()} if isinstance(known,dict) else {}
    if 'changes' in log and isinstance(log['changes'],list):
        known.update({r['file']:r['revised_sha256'] for r in log['changes'] if 'revised_sha256' in r})
    items=data.get('artifacts',data.get('files',[]))
    if isinstance(items,dict):items=list(items.values())
    if not isinstance(items,list):items=[]
    if not items:review.append('Check paths against custom output fields')
    for obj in items:
        name=obj.get('path',obj.get('file')) if isinstance(obj,dict) else obj
        if not isinstance(name,str):review.append('Review custom artifact descriptor');continue
        path=(out/name).resolve()
        if not path.is_relative_to(out) or not path.is_file() or path==result:
            errors.append('Missing or outside delivery folder: '+name);continue
        entry=inspect_export(path)
        checked[name]=entry
        expected=known.get(path.relative_to(out).as_posix()) or known.get('files/'+path.name) or known.get(path.name)
        if expected and expected!=entry['sha256']:errors.append('Export differs from generation record: '+name)
        if isinstance(obj,dict) and obj.get('sha256') and obj['sha256']!=entry['sha256']:errors.append('Incorrect result hash: '+name)
        if not expected and path.suffix.lower() in ('.pptx','.svg','.drawio'):
            review.append('Verify edited or renamed file against source: '+name)
    decks=[v for v in checked.values() if 'size_emu' in v]
    previews=[v for v in checked.values() if 'sizes_pt' in v]
    if len(decks)==len(previews)==1:
        d,p=decks[0],previews[0]
        if d['pages']!=p['pages'] or any(abs(pt-emu/12700)>1 for dims in p['sizes_pt'] for pt,emu in zip(dims,d['size_emu'])):
            errors.append('Review PPTX and PDF page count or page size mismatch')
    if not any(n.lower().endswith(('.png','.pdf')) for n in checked):review.append('Confirm rendered previews')
    if not any(n.lower().endswith(('.pptx','.svg','.drawio')) for n in checked):review.append('Confirm editable source')
    if fields and not errors and keys is not None:
        payload=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
        with result.open('x',encoding='utf8') as stream:stream.write(payload+'\n')
    return dict(scope='structural checks only',case_id=task.get('case_id'),required=keys,errors=errors,review=review,
                artifacts=checked,written=bool(fields and not errors and keys is not None))

def main_check():
    p=argparse.ArgumentParser(description='Check the actual case contract and listed exports. Does not verify scientific claims.')
    p.add_argument('case');p.add_argument('folder');p.add_argument('--fields');p.add_argument('--record')
    try:
        report=verify(**vars(p.parse_args()))
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return 1 if report['errors'] else 2 if report['required'] is None else 0
    except Exception as exc:
        print(json.dumps(dict(errors=[str(exc)]),ensure_ascii=False));return 1

def read(p):return Path(p).read_text(encoding='utf-8-sig')
def validate(case,source,plan,work,dest):
    from check_optics import check
    from flow import audit
    from optics import require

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

if __name__=='__main__':
    if len(sys.argv)==6 and all(not arg.startswith('--') for arg in sys.argv[1:]):
        print(validate(*sys.argv[1:]))
    else:sys.exit(main_check())
