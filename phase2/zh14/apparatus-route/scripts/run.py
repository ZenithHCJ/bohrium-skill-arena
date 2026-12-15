"""One reviewed brief -> artifacts and a separate, honest run record."""
import argparse,sys,json,os,hashlib,time,unicodedata,traceback
from pathlib import Path
from collections import defaultdict
from decimal import Decimal

MODE = 'apparatus'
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
    if MODE=='revision' and job.get('patches'):bind('input',decks)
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
    if MODE=='summary' or MODE=='apparatus':types={'paper':'.pdf'}
    for key in types:
        if job.get(key):
            f=Path(job[key])
            check(f.is_file() and f.suffix.lower()==types[key],'missing or invalid '+key)
            if types[key]=='.pdf':
                with f.open('rb') as stream:check(b'%PDF-' in stream.read(1024),'expected original PDF, not a download page')
            else:
                import zipfile
                with zipfile.ZipFile(f) as z:check('ppt/presentation.xml' in z.namelist(),'invalid PPTX')
            log['sources'][key]=dict(file=f.name,sha256=sha(f))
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
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('brief',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    start=time.monotonic()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    f=args.brief.resolve()
    log=dict(skill=MODE,status='started',case_id=None,sources={},anchors=[],conflicts=[],review=[],repairs=[],checks=[],artifacts={},limitations=[])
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
        log['case_id']=a.get('case_id',f.stem)
        log['limitations']=a.get('limitations',[])
        if 'source' in a:log['locator']=a['source']
        from ingest import ingest
        ingest(a,log)
        evidence(a,log)
        save(stamp,log)
        dest=out/'files'
        if MODE in ('apparatus','summary'):
            import graphics
            dest.mkdir()
            if MODE=='apparatus' and 'edges' not in a:
                check(len(a['carriers'])==len(a['nodes'])-1,'one carrier per serial link')
                a['edges']=[[i,i+1,k] for i,k in enumerate(a['carriers'],1)]
            nodes=a['nodes'];m=len(nodes)
            order=a.get('order',list(range(1,m+1)))
            check(all(type(i)==int for i in order) and sorted(order)==list(range(1,m+1)),'order must permute all node ids')
            check(all(n.strip() for n in nodes),'empty node')
            group={1};links=[]
            for i,j,c in a['edges']:
                check(all(type(v)==int for v in (i,j,c)) and 1<=i<=m and 1<=j<=m and 1<=c<=len(a['legend']),'unknown interface')
                links.append(dict(start=i,end=j,origin=nodes[i-1],target=nodes[j-1],carrier=a['legend'][c-1],svg_id=f'e{i}-{j}'))
            for _ in nodes:
                for i,j,c in a['edges']:
                    if i in group or j in group:group.update((i,j))
            check(len(group)==m,'disconnected apparatus: verify missing links or draw separate panels')
            check(not ('carriers' in a and 'edges' in a and a['edges']!=[[i,i+1,c] for i,c in enumerate(a['carriers'],1)]),'ambiguous graph')
            save(dest/'connections.json',dict(order=order,links=links,source=a['source']))
            log['repairs'].extend(graphics.draw(a,dest,MODE))
            from figure_guard import verify
            verify(a,dest,MODE,log)
            log['plan']=a
        else:
            import slides
            slides.deliver(a,dest,MODE,log)
        log['status']='review_required' if log['review'] else 'structural_checks_passed'
    except Exception as exc:
        log.update(status='failed',error=type(exc).__name__+': '+str(exc))
        traceback.print_exc()
    finally:
        log['elapsed_script_seconds']=round(time.monotonic()-start,3)
        log['artifacts']={str(p.relative_to(out)):sha(p) for p in sorted((out/'files').glob('*')) if p.is_file()}
        save(stamp,log)
        print(log['status'],stamp)
    return 1 if log['status']=='failed' else 0
if __name__=='__main__':sys.exit(main())
