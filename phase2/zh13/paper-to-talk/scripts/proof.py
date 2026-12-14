"""Index a source PDF, extract a bounded image, or test an actual deck PDF."""
import sys,json,hashlib,re
from pathlib import Path
import pymupdf as pdf
def norm(t): return re.sub(r'\s+','',t)
mode,path,folder,*args=sys.argv[1:]
out=Path(folder)
out.mkdir(parents=True,exist_ok=False)
d=pdf.open(path)
report={'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'pages':[],'flags':[]}
if mode=='crop':
    page,x,y,u,v=map(float,args)
    p=d[int(page)-1]
    r=pdf.Rect(x,y,u,v)
    if page!=int(page) or page<1 or r.is_empty or not p.rect.contains(r): raise ValueError('invalid page or rectangle')
    p.get_pixmap(clip=r,matrix=pdf.Matrix(3,3)).save(out/'crop.png')
    report.update(page=int(page),rect=list(r),text=p.get_text(clip=r))
elif mode in ('index','review'):
    if mode=='review':
        slides=json.loads(Path(args[0]).read_text(encoding='utf8'))['slides']
        if len(slides)!=len(d): report['flags'].append('page count mismatch')
    for i,p in enumerate(d):
        text=p.get_text()
        if not text.strip(): report['flags'].append([i+1,'no readable text'])
        if mode=='review' and i<len(slides):
            for sid,name,idx,t,b in slides[i]['items']:
                if t.strip() and not re.fullmatch(r'[A-Z_]+ \(\d+\)',t) and any(norm(line) not in norm(text) for line in t.splitlines()):
                    report['flags'].append([i+1,sid,'verify visible text',t[:60]])
        report['pages'].append(dict(page=i+1,size=list(p.rect),text=text,fonts=sorted(set(x[3] for x in p.get_fonts()))))
        if mode=='review': p.get_pixmap(matrix=pdf.Matrix(1.4,1.4)).save(out/f'{i+1}.png')
else: raise ValueError(mode)
(out/'pages.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
print(report['flags'])
