"""Render a 1-based PDF page and index original text coordinates in points."""
import sys,json,hashlib
from pathlib import Path
import pymupdf as fitz

def inspect(src,page,dest,*bounds):
    raw=Path(src).read_bytes()
    with fitz.open(stream=raw,filetype='pdf') as doc:
        p=doc[int(page)-1] if 1<=int(page)<=len(doc) else None
        if p is None:raise ValueError("Invalid page")
        spans=[dict(text=s['text'],bbox=s['bbox']) for b in p.get_text('dict',flags=0)['blocks'] for l in b.get('lines',[]) for s in l['spans']]
        crop=fitz.Rect(*map(float,bounds)) if bounds else p.rect
        if crop.is_empty or not p.rect.contains(crop):raise ValueError('Use x0 y0 x1 y1 within the displayed page')
        def displayed(box):return list(fitz.Rect(box)*p.rotation_matrix)
        for span in spans:span['displayed']=displayed(span['bbox'])
        paths=[dict(box=displayed(v['rect']),type=v['type'],ops=len(v['items'])) for v in p.get_cdrawings()]
        images=[displayed(i['bbox']) for i in p.get_image_info()]
        out=Path(dest)
        out.mkdir(parents=True,exist_ok=False)
        pix=p.get_pixmap(matrix=fitz.Matrix(2,2),clip=crop)
        pix.save(str(out/'page.png'))
        data=dict(page=int(page),sha256=hashlib.sha256(raw).hexdigest(),rotation=p.rotation,rotation_matrix=list(p.rotation_matrix),unrotated_points=list(p.cropbox),scale=2,origin_px=[pix.x,pix.y],crop=list(crop),spans=spans,vector_bounds=paths,image_bounds=images)
        (out/'index.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':inspect(*sys.argv[1:])
