"""Apply reversible text substitutions to the fewest possible OOXML parts."""
from office import *
NS={'p':qn('p:sp')[1:].split('}')[0],'a':qn('a:t')[1:].split('}')[0]}
def replace_in(el,old,new):
    spans=[]
    for para in el.iter(qn('a:p')):
        row=[]
        for ch in para:
            if ch.tag==qn('a:r') and ch.find(qn('a:t')) is not None:row.append(ch.find(qn('a:t')))
            elif ch.tag in (qn('a:br'),qn('a:fld')):
                if row:spans.append(row)
                row=[]
        if row:spans.append(row)
    hits=[]
    for row in spans:
        txt=''.join(t.text or '' for t in row)
        for m in re.finditer(re.escape(old),txt):
            # Do not turn P10 into P20 when the requested identifier was P1.
            if old.isascii() and re.fullmatch('[A-Za-z0-9_]+',old) and ((m.start() and re.match('[A-Za-z0-9_]',txt[m.start()-1])) or re.match('[A-Za-z0-9_]',txt[m.end():])):continue
            hits.append((row,m.start(),m.end()))
    need(len(hits)==1,'Expected one exact occurrence, found '+str(len(hits)))
    row,start,end=hits[0];offset=0
    for t in row:
        val=t.text or '';e=offset+len(val)
        if offset<end and e>start:
            before=val[:max(0,start-offset)]
            insert=new if offset<=start else ''
            t.text=before+insert+val[max(end-offset,0):]
        offset=e
def target(s,sel):
    root=s._element;part=s.part
    if sel=='notes':
        need(s.has_notes_slide,'No existing notes')
        return s.notes_slide.part,s.notes_slide.notes_text_frame._txBody
    if sel=='title':
        el=s.shapes.title;need(el is not None,'No title placeholder. Use the shape ID.')
        return part,el._element
    if sel.startswith('cell:'):
        _,rr,cc,*which=sel.split(':')
        tables=[o for o in s.shapes if o.has_table and (not which or o.shape_id==int(which[0]))]
        need(len(which)<=1 and len(tables)==1 and int(rr)>0 and int(cc)>0,'Give the 1-based cell address and unique table ID')
        return part,tables[0].table.cell(int(rr)-1,int(cc)-1)._tc
    candidates=[o for o in s.shapes if o.has_text_frame and (str(o.shape_id)==sel or o.name==sel)]
    need(len(candidates)==1,'Object name or ID must be unique on this slide')
    return part,candidates[0]._element
def apply(j):
    a=j.a
    if j.file.suffix.lower()!='.pptx':
        need(not a.edit and not a.edits,'For editing supply the starting .pptx')
        from outline import create
        return create(j,7)
    need(not a.template and not a.layout,'Keep the original master during a local edit')
    edits=list(a.edit)
    if a.edits:
        j.register(a.edits)
        edits.extend(s for s in read(a.edits).splitlines() if s.strip() and not s.startswith('#'))
    p=Presentation(str(j.file))
    if not edits:
        def describe(o):
            row=dict(id=o.shape_id,name=o.name,text=o.text if o.has_text_frame else None,table=o.has_table,chart=o.has_chart)
            if o.has_table:
                row['cells']=[[c.text for c in tr.cells] for tr in o.table.rows]
            return row
        save(j.out/'objects.json',[[describe(o) for o in s.shapes] for s in p.slides])
        j.r['review'].append('Inspection only. Select exact edits from objects.json.');return
    if a.sha256:need(digest(j.file)==a.sha256,'Input revision differs')
    parts={}
    for ix,e in enumerate(edits,1):
        try:
            addr,old,new=e.split('|',2)
            need(old!=new and bool(old) and bool(new.strip()) and '\n' not in new,'Specify original and replacement')
            page,tag=addr.split(':',1);page=int(page)
            need(1<=page<=len(p.slides),'No such page')
            part,el=target(p.slides[page-1],tag)
            replace_in(el,old,new)
            path=str(part.partname).lstrip('/')
            parts[path]=part.blob
            j.r['changes'].append(dict(target=addr,before=old,after=new,part=path))
            if units(new)>units(old)*1.3:j.r['review'].append('Verify line wrapping at '+addr)
        except (ValueError,IndexError,TypeError,KeyError) as err:j.flag(ix,err)
    need(parts,'No safe change applied. Inspect the original again.')
    f=j.out/('draft.pptx' if j.r['uncertainty'] else 'deck.pptx')
    from zipfile import ZIP_DEFLATED
    with ZipFile(j.file) as src,ZipFile(f,'x',compression=ZIP_DEFLATED) as dst:
        for n in src.namelist():dst.writestr(n,parts[n] if n in parts else src.read(n))
    with ZipFile(j.file) as src,ZipFile(f) as dst:
        changed=sorted(n for n in src.namelist() if src.read(n)!=dst.read(n))
        need(set(changed)<=set(parts),'Non-target XML changed')
    j.r['changed_parts']=changed
    finish(j,f,size(p),len(p.slides))
def main(kind):
    p=pgparser('Edit selected original text or create a presentation from an outline')
    p.add_argument('--edit',action='append',default=[])
    p.add_argument('--edits',type=Path)
    p.add_argument('--sha256')
    p.set_defaults(paper=None)
    run(p,apply)
