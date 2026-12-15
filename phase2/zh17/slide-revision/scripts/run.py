"""One reviewed brief -> artifacts and a separate, honest run record."""
import argparse,sys,json,os,hashlib,time,unicodedata
from pathlib import Path
from collections import defaultdict
from decimal import Decimal

MODE = 'revision'
def check(ok,why):
    if not ok:raise ValueError(why)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(p,x):
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    tmp.replace(p)
def norm(t):return ''.join(unicodedata.normalize('NFKC',str(t)).split())
def infer(job,log):
    if 'folder' not in job:return
    root=Path(job['folder'])
    check(root.is_dir(),'folder does not exist')
    files=[p for p in root.iterdir() if p.is_file() and not p.name.startswith('~$')]
    papers=[p for p in files if p.suffix.lower()=='.pdf']
    decks=[p for p in files if p.suffix.lower()=='.pptx']
    def bind(key,candidates):
        if key in job:return
        check(len(candidates)==1,'specify '+key+' explicitly')
        job[key]=str(candidates[0])
        log['repairs'].append(['matched',key,candidates[0].name])
    if 'paper' not in job and (job.get('anchors') or len(papers)==1 or any(isinstance(r,list) and len(r)>5 and 'clip' in r[5] for r in job.get('slides',[]))):
        bind('paper',papers)
    if MODE=='revision' and (job.get('patches') or job.get('changes')):bind('input',decks)
    if MODE=='transfer':
        if 'template' not in job:
            bind('template',[p for p in decks if p.stem.lower() in ('target','template','模板','目标模板')])
        bind('input',[p for p in decks if p.resolve()!=Path(job['template']).resolve()])
    if MODE in ('paper','talk') or (MODE=='revision' and 'slides' in job):
        if decks:bind('template',decks)
def evidence(job,log):
    infer(job,log)
    if MODE=='transfer':
        check(Path(job['input']).resolve()!=Path(job['template']).resolve(),'identify distinct source and template')
    types={'paper':'.pdf','template':'.pptx','input':'.pptx'}
    for key in types:
        if job.get(key):
            f=Path(job[key])
            check(f.is_file() and f.suffix.lower()==types[key],'missing or invalid '+key)
            if types[key]=='.pdf':
                with f.open('rb') as stream:check(b'%PDF-' in stream.read(1024),'expected original PDF, not a download page')
            else:
                import zipfile
                with zipfile.ZipFile(f) as z:check('ppt/presentation.xml' in z.namelist(),'invalid PPTX')
            h=sha(f)
            check(h==job.get(key+'_sha256',h),'Unexpected version of '+key)
            if key=='input':check(job.get('before_sha256',h)==h,'Original PPTX changed')
            log['sources'][key]=dict(file=f.name,sha256=h)
    if job.get('anchors') and not job.get('paper'):raise ValueError('anchors require paper')
    if job.get('anchors'):
        import pymupdf as pdf
        with pdf.open(job['paper']) as doc:
            for page,quote in job['anchors']:
                check(type(page)==int and 1<=page<=len(doc) and norm(quote),'invalid anchor')
                hit=norm(quote) in norm(doc[page-1].get_text())
                log['anchors'].append(dict(page=page,quote=quote,found=hit))
                if not hit:log['review'].append('Inspect anchor on PDF page '+str(page))
    by_key=defaultdict(list)
    for row in job.get('facts',[]):
        ref,metric,condition,unit,value,location=row
        check(all(v is not None and str(v).strip() for v in row) and Decimal(str(value)).is_finite(),'incomplete measurement')
        by_key[(metric,condition,unit)].append(row)
    for key,rows in by_key.items():
        if len({Decimal(str(r[4])) for r in rows})>1:
            log['conflicts'].append(dict(key=key,observations=rows))
    if log['conflicts']:
        check(str(job.get('conflict_note','')).strip(),'conflicting measurements: resolve against the source or omit and document')
        log['review'].append('Conflict decision requires human review: '+job['conflict_note'])
    if job.get('facts'):log['measurements']=job['facts']
def write_result(out,record,plan):
    """Emit result.json beside the working record; preserve the original contract."""
    case=(plan or {}).get('case_id')
    res=dict(case_id=case,status=record.get('status'),deliverable=record.get('deliverable'),
             artifacts=record.get('artifacts') or record.get('sha256') or {},
             sources=record.get('sources') or {},pending=record.get('pending') or [],
             review=record.get('review') or [],repairs=record.get('repairs') or [])
    ci=Path('/input/case.json')
    if ci.is_file():
        try:
            contract=json.loads(ci.read_text(encoding='utf-8-sig')).get('output_contract')
        except Exception:
            contract=None
        if isinstance(contract,dict):
            merged=dict(contract)
            for k,v in res.items():merged.setdefault(k,v)
            merged['case_id']=case
            res=merged
    Path(out).mkdir(parents=True,exist_ok=True)
    (Path(out)/'result.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf8')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('brief',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    start=time.monotonic()
    out=args.out.resolve()
    requested=out
    if out.exists():
        out=next(requested.with_name(requested.name+'-'+str(i)) for i in range(2,10000) if not requested.with_name(requested.name+'-'+str(i)).exists())
    out.mkdir(parents=True,exist_ok=False)
    f=args.brief.resolve()
    log=dict(skill=MODE,status='started',pending=[],case_id=None,sources={},anchors=[],conflicts=[],review=[],repairs=[],checks=[],artifacts={},limitations=[])
    stamp=out/'run.json'
    save(stamp,log)
    try:
        os.chdir(f.parent)
        log['brief_sha256']=sha(f)
        def unique(items):
            obj=dict(items)
            check(len(obj)==len(items),'duplicate JSON keys; keep one confirmed value')
            return obj
        a=json.loads(f.read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
        check(type(a.get('strict',False)) is bool,'strict must be true or false')
        if requested!=out:log['repairs'].append(['new folder',out.name])
        log['case_id']=a.get('case_id',f.stem)
        log['limitations']=a.get('limitations',[])
        if 'source' in a:log['locator']=a['source']
        from ingest import ingest
        ingest(a,log)
        if 'changes' in a:
            check('input' in a,'Specify input PPTX for local edits')
        evidence(a,log)
        save(stamp,log)
        dest=out/'.incomplete'
        import slides
        if 'changes' in a:
            import patch
            patch.run(a,dest,log)
        else:slides.deliver(a,dest,MODE,log)
        import dimensions
        dimensions.audit(dest,a,MODE,log)
        for key,item in log['sources'].items():
            check(sha(a[key])==item['sha256'],'Source changed during generation: '+key)
        check(sha(f)==log['brief_sha256'],'Plan changed during generation')
        if log['pending']:
            save(dest/'pending.json',log['pending'])
            (dest/'deck.pptx').rename(dest/'draft.pptx')
            log['status']='partial'
        else:
            log['status']='review_required' if log['review'] else 'structural_checks_passed'
        dest.rename(out/'files')
        log['deliverable']='files/draft.pptx' if log['pending'] else 'files/deck.pptx'
    except Exception as exc:
        log.update(status='blocked',error=type(exc).__name__+' '+str(exc))
        log['review'].append('Correct the indicated original or conflicting instructions. Do not deliver .incomplete files.')
        save(out/'review.json',dict(status='blocked',reason=log['error'],pending=log['pending'],fixes=log['repairs'],action='核对原稿与本次指令。只重试有改动的输入，勿将未通过核对的暂存件作为成稿。'))
        print(log['error'],file=sys.stderr)
    finally:
        log['elapsed_script_seconds']=round(time.monotonic()-start,3)
        log['artifacts']={str(p.relative_to(out)):sha(p) for p in sorted((out/'files').glob('*')) if p.is_file()}
        save(stamp,log)
        try:write_result(out,log,json.loads(f.read_text(encoding='utf-8-sig')))
        except Exception:pass
        print(log['status'],stamp)
    return 1 if log['status']=='blocked' else 0
if __name__=='__main__':sys.exit(main())
