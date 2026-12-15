"""Verify user-selected textual evidence against physical PDF pages. No OCR or fuzzy matching."""
from pathlib import Path
import json,hashlib,sys,unicodedata
import pymupdf as pdf

def normalize(text):
    return ' '.join(unicodedata.normalize('NFC',text).split())

def verify(source,lines):
    found=[]
    with pdf.open(source) as doc:
        for i,line in enumerate(lines,1):
            if not line.strip():continue
            page,quote=line.strip().split(maxsplit=1)
            p=int(page)
            if not 1<=p<=len(doc):raise ValueError('Invalid page on line '+str(i))
            raw=normalize(doc[p-1].get_text())
            q=normalize(quote)
            if not q or q not in raw:raise ValueError(f'Unmatched line {i} on page {p}. Review original or use a visual region.')
            found.append(dict(page=p,quote=quote,matches=raw.count(q)))
    if not found:raise ValueError('No passages')
    return dict(file=Path(source).name,sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),passages=found)

if __name__=='__main__':
    src,refs,out=sys.argv[1:]
    report=verify(src,Path(refs).read_text('utf-8-sig').splitlines())
    with Path(out).open('x',encoding='utf8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
