"""Simultaneous plain text edits on a copy, with part-level integrity checks."""
import json,hashlib,re,sys
from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict
from lxml import etree as E
from pptx import Presentation
import deck
NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
def need(ok,message):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def normalized(root):
    from copy import deepcopy
    doc=deepcopy(root)
    for t in doc.iter('{'+NS['a']+'}t'):t.text=''
    return E.tostring(doc,method='c14n')
def rawdoc(b):return E.fromstring(b,parser=E.XMLParser(resolve_entities=False,no_network=True))
def fit_authorized(a,pr,report,roots,log):
    """Fit only text boxes explicitly targeted by plain edits and sharing one font size."""
    from text_fit import estimate
    enabled=a.get('fit_text',False)
    need(type(enabled) is bool,'fit_text must be true or false')
    if not enabled or a.get('strict'):return []
    floor=a.get('min_font_pt',16)
    need(type(floor) is int and floor>=12,'min_font_pt must be an integer of at least 12')
    adjusted=[];seen=set()
    for entry in report:
        page,sid=entry['page'],entry['id']
        if entry['where']!='slide' or 'cell' in entry or (page,sid) in seen:continue
        seen.add((page,sid))
        shape=next((x for x in pr.slides[page-1].shapes if x.shape_id==sid),None)
        if shape is None or shape.is_placeholder or not shape.has_text_frame or shape.rotation:continue
        if len(shape.text_frame.paragraphs)!=1 or shape.text_frame.word_wrap is not True:continue
        doc=roots[entry['part']]
        expr=f'./p:cSld/p:spTree/p:sp[p:nvSpPr/p:cNvPr[@id="{sid}"]]/p:txBody/a:p'
        targets=doc.xpath(expr,namespaces=NS)
        if len(targets)!=1:continue
        par=targets[0]
        if len(par.xpath('./a:r',namespaces=NS))!=1:continue
        props=par.xpath('./a:r/a:rPr[@sz]',namespaces=NS) or par.xpath('./a:pPr/a:defRPr[@sz]',namespaces=NS)
        if len(props)!=1:continue
        attr=props[0];before=attr.get('sz')
        pt=int(before)/100
        text=''.join(par.xpath('./a:r/a:t/text()',namespaces=NS))
        fit=estimate(shape,(text,pt))
        if not fit or not fit['overflow']:continue
        for candidate in range(min(400,int(pt)),floor-1,-1):
            trial=estimate(shape,(text,candidate))
            if any(v>limit for v,limit in zip(trial['required_pt'],trial['available_pt'])):continue
            attr.set('sz',str(candidate*100))
            adjusted.append(dict(page=page,id=sid,part=entry['part'],old_pt=pt,new_pt=candidate,
                                 before=before,path=expr+('/a:r/a:rPr' if attr.getparent().tag.endswith('}r') else '/a:pPr/a:defRPr')))
            log['repairs'].append(['fit text in existing box',page,sid,pt,candidate])
            break
    return adjusted

def verify_unchanged(actual,original,part,adjusted):
    from copy import deepcopy
    clone=deepcopy(actual)
    for adj in adjusted:
        if adj['part']!=part:continue
        nodes=clone.xpath(adj['path'],namespaces=NS)
        need(len(nodes)==1 and nodes[0].get('sz')==str(adj['new_pt']*100),'Unexpected font adjustment')
        nodes[0].set('sz',adj['before'])
    need(normalized(clone)==normalized(original),'Unexpected change outside text or authorized font size')

def run(a,d,log):
    edits=a['changes']
    need(edits and not any(k in a for k in ['slides','replacements','patches','template']),'Use one editing method')
    source=Path(a['input'])
    original=sha(source.read_bytes())
    need(original==a.get('before_sha256',original),'Source changed since last review')
    pr=Presentation(str(source))
    refs={}
    for n,s in enumerate(pr.slides,1):
        refs[n,'slide']=str(s.part.partname).lstrip('/')
        if s.has_notes_slide:refs[n,'notes']=str(s.notes_slide.part.partname).lstrip('/')
    with ZipFile(source) as z:
        files=z.namelist()
        need(len(files)==len(set(files)) and not any(n.lower().startswith('_xmlsignatures/') for n in files),'Signed or ambiguous package')
        roots={n:rawdoc(z.read(n)) for n in set(refs.values())}
        queue=defaultdict(list);report=[]
        auto=not a.get('strict')
        def locate(change):
            for field in ('page','id'):
                v=change.get(field)
                if auto and isinstance(v,str) and v.strip().isdecimal():
                    change[field]=int(v);log['repairs'].append(['index',field,v,int(v)])
            need(set(change)<={'page','where','id','cell','old','new','reason','match'},'Unknown change field')
            old,new=change['old'],change['new']
            need(old and new and old!=new and not re.search(r'[\r\n\t]',old+new),'Need distinct single-line text')
            page=change['page'];loc=change.get('where','slide')
            need(type(page)==int and (page,loc) in refs,'Page or notes not present')
            name=refs[page,loc];doc=roots[name];hits=[]
            for shape in doc.xpath('.//p:sp|.//p:graphicFrame',namespaces=NS):
                sid=int(shape.xpath('./*/p:cNvPr/@id',namespaces=NS)[0])
                if 'id' in change and change['id']!=sid:continue
                if loc=='notes' and not shape.xpath('./p:nvSpPr/p:nvPr/p:ph[@type="body"]',namespaces=NS):continue
                if 'cell' in change:
                    i,j=change['cell']
                    need(type(i)==type(j)==int and min(i,j)>=1,'Use 1-based row,column')
                    paras=shape.xpath(f'.//a:tbl/a:tr[{i}]/a:tc[{j}]/a:txBody/a:p',namespaces=NS)
                else:paras=shape.xpath('./p:txBody/a:p',namespaces=NS)
                for par in paras:
                    full=''.join(par.xpath('.//a:t/text()',namespaces=NS))
                    if old not in full:continue
                    policy=change.get('match','auto')
                    need(policy in ('auto','fragment','whole','token'),'Unknown match mode')
                    if policy=='whole' and full!=old:continue
                    if policy=='token' or (policy=='auto' and re.fullmatch(r'[A-Za-z0-9_.+%-]+',old)):
                        bound=r'(?<![A-Za-z0-9_])'+re.escape(old)+r'(?![A-Za-z0-9_])'
                        if re.fullmatch(r'[+-]?[0-9.]+',old):
                            bound=r'(?<![0-9]\.)'+bound+r'(?!\.[0-9])'
                        if not re.search(bound,full):continue
                    need(not par.xpath('./a:br|./a:fld|.//a:hlinkClick|.//a:hlinkMouseOver',namespaces=NS),'Complex field or link, edit in native application')
                    chunks=par.xpath('./a:r/a:t',namespaces=NS)
                    need(''.join(t.text or '' for t in chunks)==full,'Unsupported rich text')
                    start=full.find(old)
                    need(full.find(old,start+1)<0,'Ambiguous within one paragraph')
                    hits.append((par,chunks,full,sid,start))
            need(len(hits)==1,'Missing or ambiguous old text on page '+str(page)+'; specify unique shape id, cell or more context')
            par,chunks,full,sid,start=hits[0]
            return (name,par),(start,old,new),dict(change,part=name,id=sid,where=loc)
        for index,raw in enumerate(edits,1):
            try:
                key,span,item=locate(dict(raw))
            except (KeyError,TypeError,ValueError) as exc:
                if not auto:raise
                log['pending'].append(dict(item=index,change=raw,reason=str(exc)))
                continue
            if auto and any(found==span for found,_ in queue[key]):
                log['repairs'].append(['same change once',index]);continue
            queue[key].append((span,item))
        expected={}
        for (name,par),entries in queue.items():
            changes=[]
            for span,item in entries:
                pos,old,new=span
                if any(t is not span and pos<t[0]+len(t[1]) and t[0]<pos+len(old) for t,_ in entries):
                    need(auto,'Overlapping changes on original text')
                    log['pending'].append(dict(change=item,reason='Overlapping edits on original paragraph'))
                else:changes.append(span);report.append(item)
            if not changes:continue
            chunks=par.xpath('./a:r/a:t',namespaces=NS)
            orig=[t.text or '' for t in chunks]
            sentence=''.join(orig);limit=len(sentence)
            for start,old,new in sorted(changes,reverse=True):
                end=start+len(old)
                need(end<=limit,'Overlapping changes on original text')
                limit=start
                prefix=0;suffix=0
                while prefix<min(len(old),len(new)) and old[prefix]==new[prefix]:prefix+=1
                while suffix<min(len(old),len(new))-prefix and old[-1-suffix]==new[-1-suffix]:suffix+=1
                lo=start+prefix;hi=end-suffix;core=new[prefix:len(new)-suffix]
                pos=0;slots=[]
                for t,o in zip(chunks,orig):
                    stop=pos+len(o)
                    if stop>lo and pos<hi:slots.append((t,max(0,lo-pos),min(stop,hi)-pos))
                    pos=stop
                if lo==hi:
                    pos=0
                    for t,o in zip(chunks,orig):
                        if pos<=lo<=pos+len(o) and o:
                            slots=[(t,lo-pos,lo-pos)];break
                        pos+=len(o)
                need(slots,'No editable span')
                for ix,(t,begin,finish) in enumerate(slots):
                    run_text=t.text or '';n=len(core) if ix==len(slots)-1 else finish-begin
                    t.text=run_text[:begin]+core[:n]+run_text[finish:];core=core[n:]
                sentence=sentence[:start]+new+sentence[end:]
            need(''.join(x.text or '' for x in chunks)==sentence,'Unexpected text outside replacement')
            expected[name]=roots[name]
        need(expected,'No unambiguous edits. Recheck pending items against the original.')
        adjusted=fit_authorized(a,pr,report,roots,log)
        d.mkdir(exist_ok=False)
        dest=d/'deck.pptx'
        with ZipFile(dest,'x') as target:
            for n in files:
                value=E.tostring(expected[n],encoding='UTF-8',xml_declaration=True,standalone=True) if n in expected else z.read(n)
                target.writestr(n,value,compress_type=z.getinfo(n).compress_type)
        with ZipFile(dest) as test:
            need(not test.testzip() and files==test.namelist(),'PPTX damaged')
            for n in files:
                if n in expected:
                    actual=rawdoc(test.read(n))
                    verify_unchanged(actual,rawdoc(z.read(n)),n,adjusted)
                    need(E.tostring(actual,method='c14n')==E.tostring(expected[n],method='c14n'),'Wrong readback')
                else:need(test.read(n)==z.read(n),'Changed unrelated part '+n)
    need(len(Presentation(str(dest)).slides)==len(pr.slides) and sha(source.read_bytes())==original,'Slide count or input changed')
    audit=dict(changes=report,font_changes=adjusted,before_sha256=original,after_sha256=sha(dest.read_bytes()),changed_parts=sorted(expected),unchanged_parts=len(files)-len(expected))
    (d/'changes.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    log.update(changes=audit)
    log['checks'].append('CRC, XML outside text and authorized sizes, target shape and all untouched ZIP members')
    log['review'].append('Inspect wrapping and clipping in the target editor')
    try:log['preview']=deck.render(dest)
    except Exception as exc:log['review'].append(str(exc))
    if (d/'deck.pdf').exists():
        import pymupdf as pdf
        with pdf.open(d/'deck.pdf') as doc:
            for n,page in enumerate(doc,1):page.get_pixmap(matrix=pdf.Matrix(1.25,1.25)).save(d/f'page-{n}.png')
    else:log['review'].append('Native PDF renderer unavailable')

