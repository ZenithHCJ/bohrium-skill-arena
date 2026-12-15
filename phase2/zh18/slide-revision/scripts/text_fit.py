"""Check live text, using actual PDF line extents when uniquely recoverable."""
from unicodedata import normalize,east_asian_width
from itertools import combinations

def compact(s):
    return ''.join(normalize('NFKC',s).split())

def estimate(shape,replace=None,cell=None):
    """Approximate plain text in points. Never call a font estimate a render."""
    frame=shape.text_frame
    margin=shape if cell is not None else frame
    w,h=cell if cell is not None else (shape.width,shape.height)
    width=(w-margin.margin_left-margin.margin_right)/12700
    height=(h-margin.margin_top-margin.margin_bottom)/12700
    if min(width,height)<=0:return None
    total=0;longest=0
    for p in frame.paragraphs:
        if replace is not None:
            text,pt=replace
        else:
            text=p.text
            pts=[r.font.size or p.font.size for r in p.runs if r.text]
            if not pts or not all(pts):return None
            pt=max(pts)/12700
        count=1;line=0
        for ch in text:
            adv=pt*(1.0 if east_asian_width(ch) in 'WF' else .32 if ch.isspace() else .56)
            if ch in '\n\v' or (line and line+adv>width and frame.word_wrap is not False):
                line=0;count+=1
            if ch not in '\n\v':
                line+=adv;longest=max(longest,line)
        spacing=p.line_spacing
        line_height=(spacing/12700 if isinstance(spacing,int) else 1.2*pt*(spacing or 1))
        total+=max(pt,line_height)*count+((p.space_before or 0)+(p.space_after or 0))/12700
    return dict(method='estimate',required_pt=[round(longest,1),round(total,1)],
                available_pt=[round(width,1),round(height,1)],
                overflow=total>height+2 or longest>width+2)

def pdf_lines(page):
    if page is None:return []
    out=[]
    for b in page.get_text('dict',flags=0)['blocks']:
        for line in b.get('lines',[]):
            text=compact(''.join(s['text'] for s in line['spans']))
            if text:out.append((text,line['bbox']))
    return out

def match(text,lines):
    """Join consecutive wrapped lines. Ambiguous or fragmented runs fall back to estimates."""
    found=[]
    for i in range(len(lines)):
        if not text.startswith(lines[i][0]):continue
        cursor=0
        for j in range(i,len(lines)):
            part=lines[j][0]
            if not text.startswith(part,cursor):break
            cursor+=len(part)
            if cursor==len(text):
                found.append([box for _,box in lines[i:j+1]])
                break
    return found[0] if len(found)==1 else []

def audit_page(slide,number,page,info,targets=None):
    lines=pdf_lines(page)
    rendered={}
    for x in slide.shapes:
        if x.has_table:
            table=x.table
            for i,row in enumerate(table.rows):
                for j,c in enumerate(row.cells):
                    if c.is_spanned or not c.text.strip():continue
                    width=sum(table.columns[r].width for r in range(j,j+c.span_width))
                    height=sum(table.rows[r].height for r in range(i,i+c.span_height))
                    item=dict(page=number,id=x.shape_id,cell=[i+1,j+1])
                    result=estimate(c,cell=(width,height))
                    if not result:
                        small=estimate(c,(c.text,12),cell=(width,height)) if len(c.text_frame.paragraphs)==1 else None
                        result=dict(method='manual',risk_at_12pt=small['overflow'] if small else None)
                    item.update(result)
                    info['text_checks'].append(item)
                    if item.get('overflow'):info['text_overflow'].append(item)
            continue
        if not x.has_text_frame or not x.text.strip():continue
        sid=x.shape_id
        if targets is not None and sid not in targets:continue
        item=dict(page=number,id=sid)
        if x.rotation or None in (x.width,x.height,x.left,x.top):
            item.update(method='manual')
        else:
            boxes=match(compact(x.text),lines)
            if boxes:
                rendered[sid]=boxes
                a,b,w,h=[v/12700 for v in (x.left,x.top,x.width,x.height)]
                over=any(l<a-3 or t<b-3 or r>a+w+3 or d>b+h+3 for l,t,r,d in boxes)
                item.update(method='pdf',lines=boxes,overflow=over)
            else:
                item.update(estimate(x) or dict(method='manual'))
        info['text_checks'].append(item)
        if item.get('overflow'):info['text_overflow'].append(item)
    for a,b in combinations(rendered,2):
        if any(min(x[2],y[2])-max(x[0],y[0])>2 and min(x[3],y[3])-max(x[1],y[1])>3
               for x in rendered[a] for y in rendered[b]):
            info['text_collisions'].append([number,a,b])
