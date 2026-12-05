"""Geometry-only layout helpers; preserve source text and expose uncertain structure."""
import bisect
import collections
import html
import re
import statistics


def bbox(words):
    return [round(min(w['x0'] for w in words),2),round(min(w['top'] for w in words),2),
            round(max(w['x1'] for w in words),2),round(max(w['bottom'] for w in words),2)]


def line_rows(words):
    rows=[]
    for w in sorted(words,key=lambda w:(w['top'],w['x0'])):
        candidates=[]
        for row in rows[-6:]:
            # A raised/lowered small glyph can overlap the body baseline even
            # when its centre differs. Use the largest glyph as the reference.
            ref=max(row,key=lambda x:x['bottom']-x['top'])
            overlap=min(w['bottom'],ref['bottom'])-max(w['top'],ref['top'])
            h=min(w['bottom']-w['top'],ref['bottom']-ref['top'])
            centre=abs((w['top']+w['bottom']-ref['top']-ref['bottom'])/2)
            if overlap>=.35*h and centre<=.7*max(w['bottom']-w['top'],ref['bottom']-ref['top']):
                candidates.append((centre,row))
        if candidates:min(candidates,key=lambda x:x[0])[1].append(w)
        else:rows.append([w])
    return [sorted(row,key=lambda w:w['x0']) for row in sorted(rows,key=lambda r:min(w['top'] for w in r))]


def column_cuts(rows,width):
    # Cluster repeated whitespace corridors. Tables must be removed first: their
    # cell boundaries are not evidence of newspaper-style text columns.
    gaps=[]
    for ri,row in enumerate(rows):
        for a,b in zip(row,row[1:]):
            if b['x0']-a['x1']>=width*.045:
                mid=(a['x1']+b['x0'])/2
                if width*.16<mid<width*.84:gaps.append((mid,ri))
    clusters=[]
    for mid,ri in sorted(gaps):
        if clusters and mid-statistics.median(x[0] for x in clusters[-1])<width*.035:clusters[-1].append((mid,ri))
        else:clusters.append([(mid,ri)])
    accepted=[]
    for cluster in clusters:
        cut=statistics.median(x[0] for x in cluster)
        support=0;crossing=0
        for row in rows:
            left=[w for w in row if w['x1']<=cut];right=[w for w in row if w['x0']>=cut]
            if any(w['x0']<cut<w['x1'] for w in row):crossing+=1
            elif left and right and min(w['x0'] for w in right)-max(w['x1'] for w in left)>=width*.045:support+=1
        if support>=3 and support>=len(rows)*.2 and support-crossing*.7>0:
            accepted.append((support-crossing*.7,cut))
    selected=[]
    for _,cut in sorted(accepted,reverse=True):
        if all(abs(cut-other)>=width*.18 for other in selected):selected.append(cut)
        if len(selected)==2:break
    return sorted(selected)


def text_and_spans(words):
    body_size=max((w.get('size',w['bottom']-w['top']) for w in words),default=0)
    body=[w for w in words if w.get('size',0)>=body_size*.9] or words
    base=statistics.median(w['bottom'] for w in body)
    spans=[];plain='';markup='';previous=None;previous_role=None
    for w in words:
        small=w.get('size',body_size)<body_size*.82
        role='superscript_candidate' if small and w['bottom']<base-body_size*.18 else ('subscript_candidate' if small and w['bottom']>base+body_size*.08 else 'baseline')
        gap=w['x0']-previous['x1'] if previous else 0
        # Touching script fragments belong to the same visual token. Ordinary
        # separated words retain spaces; never repair a line-ending hyphen here.
        sep=' ' if previous else ''
        if previous and (gap<.5 or (role!='baseline' or previous_role!='baseline') and gap<=body_size*.22):sep=''
        text=w['text'];plain+=sep+text
        escaped=html.escape(text)
        tag='sup' if role=='superscript_candidate' else ('sub' if role=='subscript_candidate' else None)
        markup+=sep+(f'<{tag}>{escaped}</{tag}>' if tag else escaped)
        spans.append({'text':text,'role':role,'bbox':bbox([w])});previous=w;previous_role=role
    return plain,markup,spans


def ordered_layout(words,width):
    rows=line_rows(words);cuts=column_cuts(rows,width);lines=[];band=[];band_id=0
    def flush():
        nonlocal band_id
        lines.extend(sorted(band,key=lambda x:(x['column'],x['bbox'][1],x['bbox'][0])))
        band.clear();band_id+=1
    for row in rows:
        spanning=False
        for cut in cuts:
            left=[w for w in row if (w['x0']+w['x1'])/2<cut];right=[w for w in row if (w['x0']+w['x1'])/2>=cut]
            if any(w['x0']<cut<w['x1'] for w in row) or (left and right and min(w['x0'] for w in right)-max(w['x1'] for w in left)<width*.045):spanning=True
        if spanning:flush();groups=[row]
        else:
            grouped=collections.defaultdict(list)
            for w in row:grouped[bisect.bisect(cuts,(w['x0']+w['x1'])/2)].append(w)
            groups=list(grouped.values())
        for group in groups:
            b=bbox(group);text,markup,spans=text_and_spans(group)
            item={'text':text,'formatted_text':markup,'spans':spans,'bbox':b,'words':group,'role':'text',
                  'size':round(statistics.median(w.get('size',0) for w in group),2),
                  'column':-1 if spanning else bisect.bisect(cuts,(b[0]+b[2])/2),'band':band_id}
            if spanning:lines.append(item)
            else:band.append(item)
    flush()
    normal=statistics.median([x['size'] for x in lines]) if lines else 0
    for line in lines:
        text=line['text'].strip()
        numbered=re.match(r'^(\d+(?:\.\d+){0,3})\s+\D',text)
        named=re.fullmatch(r'(?:Abstract|References|Bibliography|Acknowledg(?:e)?ments|Conclusion(?:s)?|摘要|参考文献)',text,re.I)
        bold=any('bold' in w.get('fontname','').lower() for w in line['words'])
        if (normal and (line['size']>normal*1.55 or bold and line['size']>normal*1.1)) or named or (numbered and len(text)<95):
            line['role']='heading_candidate'
            line['heading_level']=min(4,numbered[1].count('.')+1) if numbered else (1 if named else None)
        if re.match(r'^(?:Fig(?:ure)?\.?|Table|图|表)\s*\d',text,re.I):line['role']='caption_candidate'
    return lines,cuts


def table_structure(table,page_number,number):
    matrix=table.extract();rects=[c for row in table.rows for c in row.cells if c]
    xs=sorted(set(round(x,2) for c in rects for x in (c[0],c[2])))
    ys=sorted(set(round(y,2) for c in rects for y in (c[1],c[3])))
    cells=[];physical=[]
    for ri,row in enumerate(table.rows):
        for ci,c in enumerate(row.cells):
            value=matrix[ri][ci] if ri<len(matrix) and ci<len(matrix[ri]) else None
            cell={'row':ri,'column':ci,'bbox':list(c) if c else None,'text':value,'rowspan':None,'colspan':None}
            if c:
                x0,y0,x1,y1=[round(v,2) for v in c]
                cell.update(row=ys.index(y0),column=xs.index(x0),rowspan=ys.index(y1)-ys.index(y0),colspan=xs.index(x1)-xs.index(x0))
                physical.append(cell)
            cells.append(cell)
    markup=['<html><body><table><tbody>']
    for ri in range(len(ys)-1):
        markup.append('<tr>')
        for c in sorted((c for c in physical if c['row']==ri),key=lambda c:c['column']):
            attrs=(f' rowspan="{c["rowspan"]}"' if c['rowspan']>1 else '')+(f' colspan="{c["colspan"]}"' if c['colspan']>1 else '')
            markup.append('<td'+attrs+'>'+html.escape(c['text'] or '').replace('\n','<br/>')+'</td>')
        markup.append('</tr>')
    markup.append('</tbody></table></body></html>')
    return {'id':f'p{page_number}-t{number}','bbox':list(table.bbox),'matrix':matrix,'cells':cells,
            'grid_x':xs,'grid_y':ys,'html':''.join(markup),'structure_method':'ruling_line_geometry'}


def document_structure(pages):
    sections=[];paragraphs=[];current=None;stack=[];pending=[]
    def flush():
        if not pending:return
        page,lines=pending[0][0],[x[1] for x in pending]
        paragraph={'id':f'p{page}-para{1+sum(x["page"]==page for x in paragraphs)}','page':page,
                   'section_id':current,'line_ids':[x['id'] for x in lines],
                   'text':' '.join(x['text'] for x in lines),'bbox':[min(x['bbox'][0] for x in lines),min(x['bbox'][1] for x in lines),max(x['bbox'][2] for x in lines),max(x['bbox'][3] for x in lines)]}
        paragraphs.append(paragraph);pending.clear()
    for page in pages:
        flush()
        for line in page['lines']:
            if line['role'] in ('repeated_margin_candidate','table_text','rotated_text'):flush();continue
            if line['role']=='heading_candidate':
                flush();level=line.get('heading_level') or 1
                while stack and stack[-1][0]>=level:stack.pop()
                current='section-'+str(len(sections)+1)
                sections.append({'id':current,'title':line['text'],'level_candidate':level,
                                 'parent_id':stack[-1][1] if stack else None,'page':page['page'],'line_id':line['id'],'bbox':line['bbox']})
                stack.append((level,current));continue
            if pending:
                previous=pending[-1][1]
                gap=line['bbox'][1]-previous['bbox'][3]
                if line.get('column')!=previous.get('column') or line.get('band')!=previous.get('band') or gap>max(7,line['size']*.9) or gap<-.5 or line['role']=='caption_candidate':flush()
            pending.append((page['page'],line))
            if line['role']=='caption_candidate':flush()
    flush()
    return {'schema_version':1,'sections':sections,'paragraphs':paragraphs,
            'scope':'Geometry/numbering-based candidates. No inferred scientific content; check section/paragraph boundaries against pages.'}
