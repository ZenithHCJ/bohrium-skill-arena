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
def narrative_checks(row,options):
    """Check direct numeric assertions against the same chart. Do not infer new metrics."""
    import re
    from decimal import Decimal
    chart=options.get('chart')
    if not isinstance(chart,dict) or not chart.get('unit'):return []
    unit=str(chart['unit']).strip()
    values={Decimal(str(v)) for series in chart['series'].values() for v in series if v is not None}
    if isinstance(row,dict):
        sections=[('title',row.get('title',row.get('标题'))),('notes',row.get('notes',row.get('讲稿'))),('body',row.get('body',row.get('要点')))]
    else:sections=[('title',row[1]),('notes',row[4]),('body',row[2])]
    sections.append(('caption',options.get('caption')))
    results=[]
    number=r'([+\-−]?\d+(?:\.\d+)?)'
    metric=re.escape(unit)
    patterns=[rf'(?<![A-Za-z0-9_]){metric}\s*(?:分数|得分|值|score)?\s*(?:为|是|达到|等于|=|：|:|was\b|is\b|of\b)\s*{number}(?!\d|\.\d)',
              rf'(?:为|是|达到|等于|=|：|:|was\b|is\b|of\b)\s*{number}\s*{metric}(?![A-Za-z])']
    for key,text in sections:
        for clause in re.split(r'[，,；;。!?！？\n]',str(text or '')):
            if re.search(r'差值|变化|增加|提升|减少|提高|下降|相对|增加|delta|difference|improve',clause,re.I):continue
            for pat in patterns:
                for raw in re.findall(pat,clause,re.I):
                    v=Decimal(raw.replace('−','-'))
                    results.append(dict(field=key,unit=unit,value=raw,found=v in values))
    return results

def bind(a,log):
    refs=a.get('refs')
    if refs is None:
        log['review'].append('No per-slide PDF references. Verify all data and source locations directly.')
        return
    src=Path(a.get('paper',a.get('论文','')))
    rows=a.get('slides',a.get('页面'))
    strict=a.get('strict',False)
    require(isinstance(refs,list) and rows and len(refs)<=len(rows),'Supply one ref per slide')
    if strict:require(len(refs)==len(rows),'Missing references')
    h=checksum(src)
    require(a.get('paper_sha256',h)==h,'Source PDF changed')
    mapped=[];cache={}
    with pdf.open(src) as doc:
        def text(n):
            if n not in cache:cache[n]=norm(doc[n-1].get_text())
            return cache[n]
        for i,row in enumerate(rows,1):
            item=refs[i-1] if i<=len(refs) else None
            as_dict=isinstance(row,dict)
            if as_dict:
                require(not ('source' in row and '来源' in row),'Multiple source fields')
                key='来源' if '来源' in row else 'source'
                orig=row.get(key,'');options=row
            else:
                require(len(row) in (5,6),'Invalid slide record')
                if len(row)==5:row.append({})
                options=row[5];orig=row[3]
            loc=dict(slide=i,file_sha256=h)
            try:
                require(isinstance(item,list) and len(item) in (2,4),'Check page and quote')
                n,q=item[:2]
                if not strict and isinstance(n,str) and n.strip().isdecimal():
                    log['repairs'].append(['physical page',i,n,int(n)]);n=int(n)
                needle=norm(q) if isinstance(q,str) else ''
                require(needle,'Missing quote')
                if not (type(n)==int and 1<=n<=len(doc) and needle in text(n)):
                    require(not strict and len(needle)>=8,'Missing passage on indicated page')
                    hits=[j for j in range(1,len(doc)+1) if needle in text(j)]
                    require(len(hits)==1,'No unique match in the supplied paper')
                    require(len(item)==2 and 'clip' not in options,'Confirm crop on corrected page '+str(hits[0]))
                    require(not re.search(r'(?i)\bp(?:age|p)?\.?\s*\d+|第\s*\d+\s*页',str(orig)),'Page reference also present in slide text')
                    log['repairs'].append(['unique quote',i,n,hits[0]])
                    n=hits[0]
                loc.update(page=n,quote=q,verified=True,passage_verified=True)
                if options.get('chart') or options.get('table'):
                    from readings import inspect
                    columns=a.get('source_columns',{}).get(str(i))
                    cells=inspect(doc[n-1],options,columns,q)
                    loc['readings']=cells
                    loc['numbers_verified']=bool(cells) and all(c['verified'] for c in cells)
                    conflicts=[c for c in cells if c['match'] in ('wrong_row','number_absent','wrong_column','wrong_unit','ambiguous_table')]
                    if conflicts:
                        raise ValueError('Review original PDF page '+str(n)+' and the source row, column and unit: '+
                            ', '.join(str(c['row'])+' '+str(c['raw'])+' ('+c['match']+')' for c in conflicts))
                    claims=narrative_checks(row,options)
                    loc['narrative_checks']=claims
                    mismatches=[t['field']+' '+t['value']+' '+t['unit'] for t in claims if not t['found']]
                    require(not mismatches,'Direct statement differs from chart. Review source and context: '+', '.join(mismatches))
                    loc['verification_scope']='passage_and_numeric_cells' if loc['numbers_verified'] else 'passage_only'
                    if not loc['numbers_verified']:
                        log['review'].append(f'Slide {i}: numeric evidence is incomplete. Inspect row, column, unit and rounding against the source.')
                citation=f'{src.name} · p.{n}'
                if len(item)==4:
                    require(not any(f in options for f in ('clip','crop','table','chart','image')),'Conflicting visual sources')
                    options['clip']=[n,item[2],item[3]]
                if 'clip' in options:
                    cn,box,caption=options['clip']
                    require(cn==n and caption.strip(),'Check figure page and caption')
                    rect=pdf.Rect(box);pg=doc[n-1]
                    require(pg.rotation==0 and pg.rect.contains(rect) and min(rect.width,rect.height)>0,'Check crop bounds/rotation')
                    loc.update(rect=box,caption=caption)
                if as_dict:row[key]=' · '.join(v for v in [orig,citation] if v and v.strip())
                else:row[3]=' · '.join(v for v in [orig,citation] if v and v.strip())
            except (ValueError,TypeError,AttributeError) as exc:
                if strict:raise
                log['pending'].append(dict(slide=i,ref=item,reason=str(exc),action='核对原文和裁切位置，恢复该页后再交付'))
                rows[i-1]=['待核',f'第 {i} 页 · 引文待核',['请核对原文与图表位置，该页内容暂未展示。'],src.name,'本页待核，请勿据此引用。']
                loc.update(verified=False,verification_scope='held',reason=str(exc))
                loc.setdefault('passage_verified',False)
            mapped.append(loc)
    log['citations']=mapped
    require(any(v['verified'] for v in mapped),'No verified slide references')
def report(d,log):
    if not log.get('citations'):return
    for record,page in zip(log['citations'],log['plan']['pages']):
        record.update(title=page['title'],role=page['role'],source=page['source'])
        if 'crop' in page:
            require(page['crop']['source_sha256']==record['file_sha256'],'Source changed during generation')
            record.update(image_sha256=page['crop']['crop_sha256'])
    (d/'citations.json').write_text(json.dumps(log['citations'],ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':index(*sys.argv[1:])

