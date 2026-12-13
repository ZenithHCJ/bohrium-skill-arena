"""Apply exact, cumulative edits to route exports. Never overwrite an earlier revision."""
import json, sys, hashlib, re
from pathlib import Path
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET
import local_edit


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fragments(files,key,field,old,new):
    if field=='fill':
        if not all(re.fullmatch('#[0-9A-Fa-f]{6}',v) for v in (old,new)):
            raise ValueError('Use #RRGGBB')
        edits=[(key,'fill: '+old.lower(),'fill: '+new.lower()),
               (key,'fillColor='+old+';','fillColor='+new+';')]
    elif field in ('name','detail','tag'):
        if any(c in old+new for c in '\r\n'):
            raise ValueError('Only single-line edits supported')
        group=key+'-'+field
        cell=group if field=='tag' else key
        draw=ET.parse(files[1]).find(".//*[@id='"+cell+"']")
        if draw is None:raise ValueError('Unknown entity')
        value=draw.get('value')
        if value.splitlines().count(old)!=1:raise ValueError('Use exact displayed line, including step numbers')
        def attr(s):
            return 'value="'+escape(s,{'"':'&quot;','\n':'&#10;'})+'"'
        lines=value.splitlines()
        lines[lines.index(old)]=new
        edits=[(group,'>'+escape(old)+'<','>'+escape(new)+'<'),
               (cell,attr(value),attr('\n'.join(lines)))]
    else:
        raise ValueError('Use name, detail, tag or fill')
    return edits


def verify_chain(orders,base,*folders):
    """Rebuild each expected delta in memory using an external work order."""
    jobs=json.loads(Path(orders).read_text(encoding='utf-8-sig'))
    if not jobs or len(jobs)!=len(folders):
        raise ValueError('Provide one ordered folder per approved change')
    parent=Path(base)
    for i,(job,directory) in enumerate(zip(jobs,folders)):
        child=Path(directory)
        record=json.loads((child/'changes.json').read_text(encoding='utf8'))
        if record['history']!=jobs[:i+1] or record['change']!=job:
            raise ValueError('Unapproved revision or altered history')
        files=[parent/('figure.'+e) for e in ('svg','drawio')]
        edits=fragments(files,job['id'],job['field'],job['before'],job['after'])
        for p,edit in zip(files,edits):
            info=record['files'][p.name]
            new=child/p.name
            if (info['original_sha256']!=sha(p) or info['revised_sha256']!=sha(new)
                    or info['edits']!=[list(edit)]):
                raise ValueError('Revision digest or selector changed')
            obj,before,after=edit
            raw=p.read_bytes()
            a,b=local_edit.spans(raw)[obj]
            expected=raw[:a]+raw[a:b].replace(before.encode(),after.encode())+raw[b:]
            if raw[a:b].count(before.encode())!=1 or expected!=new.read_bytes():
                raise ValueError('Off-scope change in '+str(new))
        parent=child
    return dict(verified_versions=len(jobs),checked_files=2*len(jobs))


def revise(src,dst,key,field,old,new):
    src,dst=Path(src),Path(dst)
    if dst.exists() or not new.strip() or new==old:
        raise ValueError('Specify a new output folder and a changed value')
    files=[src/('figure.'+e) for e in ('svg','drawio')]
    previous=src/'changes.json'
    chain=[]
    if previous.exists():
        log=json.loads(previous.read_text(encoding='utf8'))
        if any(log['files'][p.name]['revised_sha256']!=sha(p) for p in files):
            raise ValueError('Parent revision changed')
        chain=log['history']
    elif (src/'audit.json').exists():
        parent=json.loads((src/'audit.json').read_text(encoding='utf8'))
        if any(parent['hashes'][p.name]!=sha(p) for p in files):
            raise ValueError('Original export changed')
    edits=fragments(files,key,field,old,new)
    for p,(obj,before,after) in zip(files,edits):
        raw=p.read_bytes()
        a,b=local_edit.spans(raw)[obj]
        if raw[a:b].count(before.encode())!=1:raise ValueError('Stale or ambiguous XML in '+p.name)
    dst.mkdir(parents=True)
    outputs={}
    for p,edit in zip(files,edits):
        outputs[p.name]=local_edit.patch(p,dst/p.name,[edit])
    change=dict(id=key,field=field,before=old,after=new)
    report=dict(change=change,history=chain+[change],files=outputs)
    (dst/'changes.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    return report


if __name__=='__main__':
    if sys.argv[1:2]==['--check']:
        print(json.dumps(verify_chain(*sys.argv[2:])))
    else:
        print(json.dumps(revise(*sys.argv[1:]),ensure_ascii=False))
