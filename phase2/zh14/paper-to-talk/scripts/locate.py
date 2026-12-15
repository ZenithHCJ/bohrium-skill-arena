"""Literal cross-check of source anchors, without judging entailment."""
import json,sys,unicodedata
from pathlib import Path
def read(f):return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def norm(t):return ''.join(unicodedata.normalize('NFKC',t).split())
pages=read(sys.argv[1])['pages']
fail=[]
for i,a in enumerate(read(sys.argv[2])['pages'],1):
    if not a.get('anchors'):fail.append([i,'no anchors'])
    for n,q in a.get('anchors',[]):
        if not norm(q) or not 1<=n<=len(pages) or norm(q) not in norm(pages[n-1]['text']):
            fail.append([i,n,q])
print(json.dumps(fail,ensure_ascii=False))
if fail: raise SystemExit('Inspect the listed page, including image-only facts.')
