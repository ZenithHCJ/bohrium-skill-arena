"""Bounded real TeX builds with retained logs, source hashes and honest status."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path


def diagnostics(text):
    patterns={'undefined_reference':r'(?:Reference|Citation) .+? undefined|There were undefined (?:references|citations)',
              'rerun_needed':r'Rerun to get cross-references right|Label\(s\) may have changed|Please \(re\)run (?:Biber|BibTeX)',
              'overfull_box':r'Overfull \\[hv]box[^\n]*',
              'missing_character':r'Missing character:[^\n]*',
              'error':r'^![^\n]*|^.+\.tex:\d+:\s*(?!(?:LaTeX|Package\s+\S+|Class\s+\S+)\s+Warning\b|(?:Overfull|Underfull)\b)\S[^\n]*|LaTeX Error:[^\n]*|Emergency stop[^\n]*'}
    return {key:re.findall(pattern,text,re.M) for key,pattern in patterns.items()}


def run(main,out,engine='auto',timeout=180):
    main=Path(main).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    if not main.is_file():return {'status':'failed','reason':'missing_main_file','source':str(main)}
    if main.suffix.lower()!='.tex':return {'status':'failed','reason':'main_file_must_be_tex'}
    declared=re.search(r'^\s*%\s*!\s*TeX\s+program\s*=\s*([\w-]+)',main.read_text(encoding='utf8',errors='replace'),re.I|re.M)
    declared_engine=declared.group(1).lower() if declared else None
    if engine=='auto' and declared_engine:
        if declared_engine not in ('latexmk','tectonic','pdflatex','xelatex','lualatex'):
            return {'status':'partial','reason':'unsupported_declared_engine','declared_engine':declared_engine}
        choices=[declared_engine]
    else:choices=['latexmk','tectonic','pdflatex'] if engine=='auto' else [engine]
    selected=next((x for x in choices if shutil.which(x)),None)
    if not selected:return {'status':'partial','reason':'tex_engine_unavailable','source':str(main),'requested_engine':engine}
    binary=shutil.which(selected)
    try:version=subprocess.run([binary,'--version'],capture_output=True,text=True,errors='replace',timeout=10).stdout[:1500]
    except (OSError,subprocess.TimeoutExpired):version='version probe unavailable'
    hashes={str(p.relative_to(main.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in main.parent.rglob('*') if p.is_file() and p.suffix.lower() in ('.tex','.bib','.cls','.sty','.bst') and out not in p.parents}
    if selected=='tectonic':cmd=[binary,'--untrusted','--keep-logs','--keep-intermediates','--outdir',str(out),str(main)]
    elif selected=='latexmk':cmd=[binary,'-pdf','-interaction=nonstopmode','-halt-on-error','-file-line-error','-outdir='+str(out),'-pdflatex=pdflatex -no-shell-escape %O %S',str(main)]
    else:cmd=[binary,'-no-shell-escape','-interaction=nonstopmode','-halt-on-error','-file-line-error','-output-directory='+str(out),str(main)]
    # Separate per-attempt folders prevent stale PDFs from being accepted as a new build.
    pdf=out/(main.stem+'.pdf')
    if pdf.exists():return {'status':'failed','reason':'output_directory_contains_existing_pdf_use_fresh_directory'}
    start=time.monotonic();logs=[];passes=[];code=None
    for n in range(1,4 if selected in ('pdflatex','xelatex','lualatex') else 2):
        remaining=timeout-(time.monotonic()-start)
        if remaining<=0:break
        try:
            completed=subprocess.run(cmd,cwd=main.parent,capture_output=True,text=True,errors='replace',timeout=remaining)
            code=completed.returncode;log=completed.stdout+'\n'+completed.stderr
        except subprocess.TimeoutExpired as e:
            code=None;log='Build timed out.\n'+str(e.stdout or '')+'\n'+str(e.stderr or '')
        logs.append(log);(out/f'pass-{n}.log').write_text(log,encoding='utf8')
        texlog=out/(main.stem+'.log');combined=log+('\n'+texlog.read_text(encoding='utf8',errors='replace') if texlog.exists() else '')
        diag=diagnostics(combined);passes.append({'pass':n,'returncode':code,'diagnostics':diag})
        if code!=0 or selected in ('tectonic','latexmk'):break
        if not diag['rerun_needed'] and not diag['undefined_reference']:break
    last=passes[-1]['diagnostics'] if passes else {}
    # A zero exit code must not make an empty/corrupt artifact count as a PDF.
    pdf_valid=False
    if pdf.is_file() and pdf.stat().st_size>5:
        with pdf.open('rb') as stream:pdf_valid=stream.read(5)==b'%PDF-'
    unresolved=any(last.get(k) for k in ('error','undefined_reference','rerun_needed','missing_character'))
    status='success' if code==0 and pdf_valid and not unresolved else ('partial' if pdf_valid else 'failed')
    return {'status':status,'engine':selected,'declared_engine':declared_engine,'version':version,'command':cmd,'cwd':str(main.parent),'source_sha256':hashes,
            'passes':passes,'elapsed_seconds':round(time.monotonic()-start,3),'pdf':str(pdf) if pdf_valid else None,'pdf_header_valid':pdf_valid,
            'scope':'Build status is not visual acceptance. Inspect rendered pages, formulas, fonts, references and all overfull-box warnings.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('main');p.add_argument('--out',required=True);p.add_argument('--engine',choices=['auto','latexmk','tectonic','pdflatex','xelatex','lualatex'],default='auto');p.add_argument('--timeout',type=int,default=180)
    a=p.parse_args();report=run(a.main,a.out,a.engine,a.timeout);Path(a.out).mkdir(parents=True,exist_ok=True)
    (Path(a.out)/'build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'status':report['status'],'reason':report.get('reason'),'pdf':report.get('pdf')},ensure_ascii=False))
    return 0 if report['status']=='success' else 1


if __name__=='__main__':raise SystemExit(main())
