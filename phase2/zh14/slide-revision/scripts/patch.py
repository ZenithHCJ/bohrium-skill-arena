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
        for change in edits:
            need(set(change)<={'page','where','id','cell','old','new','reason'},'Unknown change field')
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
                    need(not par.xpath('./a:br|./a:fld|.//a:hlinkClick|.//a:hlinkMouseOver',namespaces=NS),'Complex field or link, edit in native application')
                    chunks=par.xpath('./a:r/a:t',namespaces=NS)
                    need(''.join(t.text or '' for t in chunks)==full,'Unsupported rich text')
                    start=full.find(old)
                    need(full.find(old,start+1)<0,'Ambiguous within one paragraph')
                    hits.append((par,chunks,full,sid,start))
            need(len(hits)==1,'Missing or ambiguous old text on page '+str(page)+'; specify unique shape id, cell or more context')
            par,chunks,full,sid,start=hits[0]
            queue[name,par].append((start,old,new))
            report.append(dict(change,part=name,id=sid,where=loc))
        expected={}
        for (name,par),changes in queue.items():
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
                    need(normalized(actual)==normalized(rawdoc(z.read(n))),'Non-text structure changed')
                    need(E.tostring(actual,method='c14n')==E.tostring(expected[n],method='c14n'),'Wrong readback')
                else:need(test.read(n)==z.read(n),'Changed unrelated part '+n)
    need(len(Presentation(str(dest)).slides)==len(pr.slides) and sha(source.read_bytes())==original,'Slide count or input changed')
    audit=dict(changes=report,before_sha256=original,after_sha256=sha(dest.read_bytes()),changed_parts=sorted(expected),unchanged_parts=len(files)-len(expected))
    (d/'changes.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    log.update(changes=audit)
    log['checks'].append('CRC, XML outside text, target shape and all untouched ZIP members')
    log['review'].append('Inspect wrapping and clipping in the target editor')
    try:log['preview']=deck.render(dest)
    except Exception as exc:log['review'].append(str(exc))
    if (d/'deck.pdf').exists():
        import pymupdf as pdf
        with pdf.open(d/'deck.pdf') as doc:
            for n,page in enumerate(doc,1):page.get_pixmap(matrix=pdf.Matrix(1.25,1.25)).save(d/f'page-{n}.png')
    else:log['review'].append('Native PDF renderer unavailable')

