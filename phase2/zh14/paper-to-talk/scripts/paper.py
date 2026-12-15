"""Index actual physical pages and bind each slide to a passage or confirmed clip."""
from pathlib import Path
import hashlib,json,sys,re,unicodedata
import pymupdf as pdf
def require(ok,msg):
    if not ok:raise ValueError(msg)
def norm(x):return ''.join(unicodedata.normalize('NFKC',x).split())
def checksum(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def index(f,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    result={'source':Path(f).name,'sha256':checksum(f),'pages':[]}
    with pdf.open(f) as doc:
        for i,page in enumerate(doc,1):
            blocks=page.get_text('blocks',sort=True)
            lines=[{'box':list(b[:4]),'text':b[4].strip()} for b in blocks if not b[6]]
            images=[im['bbox'] for im in page.get_image_info()]
            scale=min(1,850/max(page.rect.width,page.rect.height))
            name=f'page-{i}.png'
            page.get_pixmap(matrix=pdf.Matrix(scale,scale)).save(out/name)
            result['pages'].append(dict(page=i,size=list(page.rect),rotation=page.rotation,text=page.get_text(),
                blocks=lines,image_boxes=images,preview=name,preview_scale=scale,needs_visual_read=not bool(lines)))
    (out/'index.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(len(result['pages']),'physical pages in',out)
def bind(a,log):
    refs=a.get('refs')
    if refs is None:return
    src=Path(a.get('paper',a.get('论文','')))
    rows=a.get('slides',a.get('页面'))
    require(isinstance(refs,list) and len(refs)==len(rows)>0,'Supply one ref per slide')
    h=checksum(src)
    require(a.get('paper_sha256',h)==h,'Source PDF changed')
    mapped=[]
    with pdf.open(src) as doc:
        for i,(row,item) in enumerate(zip(rows,refs),1):
            require(isinstance(item,list) and len(item) in (2,4),'Use [page,quote] or [page,quote,box,caption]')
            n,q=item[:2]
            require(type(n)==int and 1<=n<=len(doc),'Physical page out of range')
            pg=doc[n-1]
            require(isinstance(q,str) and norm(q) and norm(q) in norm(pg.get_text()),'Missing passage on physical page '+str(n))
            citation=f'{src.name} · p.{n}'
            loc={'slide':i,'page':n,'quote':q,'file_sha256':h}
            if isinstance(row,dict):
                key='来源' if '来源' in row else 'source';orig=row.get(key,'')
                row[key]=' · '.join(v for v in [orig,citation] if v and v.strip())
                options=row
            else:
                require(len(row) in (5,6),'Invalid slide record')
                row[3]=' · '.join(v for v in [row[3],citation] if v and v.strip())
                if len(row)==5:row.append({})
                options=row[5]
            if len(item)==4:
                require(not any(f in options for f in ('clip','crop','table','chart','image')),'Conflicting visual sources')
                options['clip']=[n,item[2],item[3]]
            if 'clip' in options:
                cn,box,caption=options['clip']
                require(cn==n and caption.strip(),'Crop and citation must identify the same page')
                rect=pdf.Rect(box)
                require(pg.rotation==0 and pg.rect.contains(rect) and min(rect.width,rect.height)>0,'Check crop bounds/rotation')
                loc.update(rect=box,caption=caption)
            mapped.append(loc)
    log['citations']=mapped
def report(d,log):
    if not log.get('citations'):return
    for record,page in zip(log['citations'],log['plan']['pages']):
        record.update(title=page['title'],role=page['role'],source=page['source'])
        if 'crop' in page:
            require(page['crop']['source_sha256']==record['file_sha256'],'Source changed during generation')
            record.update(image_sha256=page['crop']['crop_sha256'])
    (d/'citations.json').write_text(json.dumps(log['citations'],ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':index(*sys.argv[1:])

