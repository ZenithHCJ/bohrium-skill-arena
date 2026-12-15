"""Read original pages, render a plan, review, then publish a verified four-format bundle."""
import argparse,hashlib,json,shutil,re
from pathlib import Path
import pymupdf as pdf
from flow import build
from delivery import validate
from native import inspect
from passages import verify
from optics import require,parse

def find(src,terms):
    """Locate literal text without assuming the figure page or interpreting the result."""
    require(terms,'Supply one or more search terms')
    with pdf.open(src) as doc:
        for n,page in enumerate(doc,1):
            text=' '.join(page.get_text().split())
            for term in terms:
                m=re.search(re.escape(term),text,re.I)
                if m:print(n,term,text[max(0,m.start()-32):m.end()+78])

def dump(p,data):
    p.write_text(json.dumps(data,indent=2,ensure_ascii=False),'utf8')

def read(p):
    return json.loads(p.read_text('utf-8-sig'))

def outcomes(lines,names,bindings):
    if not names:return lines
    _,nodes,paths,_,existing,_=parse('\n'.join(lines))
    tags=[]
    number=0
    for kind,seq,ref in paths:
        for i,k in enumerate(seq[:-1]):
            if k not in nodes:continue
            number+=1
            if kind not in ('accept','reject') or nodes[k]['symbol']!='gate':continue
            node=nodes[k]
            x,y=node['x']/144,node['y']/110
            dest=seq[i+1]
            if ',' in dest:u,v=map(float,dest.split(','))
            else:u,v=nodes[dest]['x']/144,nodes[dest]['y']/110
            px,py=(x+u)/2,(y+v)/2
            if abs(u-x)>abs(v-y):py-=.2
            else:px+=.26
            bindings['tag-'+str(len(existing)+len(tags)//2+1)]='ray-'+str(number)
            tags.extend(['@ '+ref,f'% {px} {py} '+names[kind=='reject']])
    return lines+tags

def scan(src,root,pages):
    root.mkdir(parents=True,exist_ok=True)
    with pdf.open(src) as doc:
        print(len(doc),'pages')
        for spec in pages:
            lo,_,hi=spec.partition('-')
            require(1<=int(lo)<=int(hi or lo)<=len(doc),'Invalid page range')
            for n in range(int(lo),int(hi or lo)+1):
                page=doc[n-1]
                text=page.get_text()
                (root/f'p{n}.txt').write_text(text,'utf8')
                z=min(2,1400/max(page.rect))
                page.get_pixmap(matrix=pdf.Matrix(z,z)).save(root/f'p{n}.png')
                print(n,' '.join(text.split())[:95])

def draft(j,src,job):
    raw=(j/'plan.txt').read_text('utf-8-sig')
    seq=1
    while (j/f'draft{seq}').exists():seq+=1
    w=j/f'draft{seq}'
    w.mkdir()
    plan=w/'render.txt'
    lines=[];changes=[];refs=[];branches={};names=[];totals=[]
    scale=1
    for row in raw.splitlines():
        row=row.strip()
        if row.startswith('* '):scale=float(row[2:])
        elif row.startswith(': '):
            names=row[2:].split(' | ')
            require(len(names)==2 and all(names),'Use : Yes | No')
        elif row.startswith('& '):
            label,total,*parts=row[2:].split()
            require(parts and all(z.isdigit() for z in [total]+parts),'Expected nonnegative counts')
            delta=int(total)-sum(map(int,parts))
            require(delta==0,f'Count discrepancy {label}: {delta}. Check denominators or explicitly document unresolved gaps.')
            totals.append(label+' '+total+' = '+' + '.join(parts))
        elif row.startswith('+ '):changes.append(row[2:])
        elif row.startswith('~ '):refs.append(row[2:])
        elif row.startswith('= '):
            _,k,*targets=row.split()
            require(k not in branches,'Repeated expectation '+k)
            branches[k]=targets
        else:lines.append(row)
    bindings={}
    plan.write_text('\n'.join(outcomes(lines,names,bindings)),'utf8')
    confirmed=verify(src,refs) if refs else None
    _,nodes,paths,_,_,_=parse(plan.read_text('utf8'))
    targets={k:set() for k in nodes}
    for _,parts,_ in paths:
        ids=[v for v in parts if ',' not in v]
        for k in ids:require(k in nodes,'Unknown target '+k)
        for a,b in zip(ids,ids[1:]):targets[a].add(b)
    for k,expected in branches.items():
        require(k in targets and set(expected)==targets[k],f'Check {k}: expected {expected}, found {targets.get(k)}')
    out=w/'files'
    build(plan,src,out,job,spread=True,bindings=bindings,type_scale=scale)
    r=read(out/'result.json')
    if refs:r['sources'][0].update(confirmed)
    if branches:dump(w/'expected.json',branches)
    stats=inspect(out,2,w/'expected.json' if branches else None)
    r['checks'].append('Native XML, live text, embedded fonts and preview verified: '+str(stats))
    if branches:r['checks'].append('Checked direct outcomes: '+json.dumps(branches))
    if totals:r['checks'].append('Arithmetic only, supplied partitions: '+' / '.join(totals))
    r['change_log']=changes or ['Reconstructed from the indicated source regions.']
    moved=[k for k,e in read(out/'evidence.json')['edges'].items() if e.get('spread')]
    if moved:r['change_log'].append('Offset overlapping schematic ports: '+', '.join(moved))
    dump(out/'result.json',r)
    warnings=validate(job,src,plan,out,out)
    with pdf.open(out/'figure.pdf') as doc:
        page=doc[0]
        z=min(1.4,1500/page.rect.width)
        page.get_pixmap(matrix=pdf.Matrix(z,z)).save(w/'view.png')
    dump(w/'state.json',dict(plan=hashlib.sha256(raw.encode()).hexdigest(),case=hashlib.sha256(job.read_bytes()).hexdigest(),warnings=warnings[:-1],
          hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir()}))
    print('Review',w/'view.png','and compare source. Warnings:',warnings[:-1])

def send(j,src,job,dest,status):
    attempts=[p for p in j.glob('draft*') if re.fullmatch('draft[0-9]+',p.name)]
    require(attempts,'Build a draft first')
    w=max(attempts,key=lambda p:int(p.name[5:]))
    require((w/'state.json').is_file(),'Latest build incomplete. Correct the reported issue and rebuild.')
    state=read(w/'state.json')
    require(state['case']==hashlib.sha256(job.read_bytes()).hexdigest(),'Work order changed, rebuild')
    out=w/'files'
    require(hashlib.sha256((j/'plan.txt').read_text('utf-8-sig').encode()).hexdigest()==state['plan'],'Plan changed, rebuild')
    for name,digest in state['hashes'].items():
        require(hashlib.sha256((out/name).read_bytes()).hexdigest()==digest,'Changed draft '+name)
    require(status=='partial' or not state['warnings'],'Resolve warnings first or mark partial')
    r=read(out/'result.json')
    r['status']=status
    if status=='complete':r['checks'].append('Operator confirmed visual review and source comparison.')
    else:require(r['limitations'],'Explain partial delivery with ? in the plan')
    validate(job,src,w/'render.txt',out,out)
    require(not dest.exists() or not any(dest.iterdir()),'Use empty delivery directory')
    dest.mkdir(parents=True,exist_ok=True)
    for name in r['artifacts']:shutil.copyfile(out/name,dest/name)
    dump(dest/'result.json',r)
    print(status,validate(job,src,w/'render.txt',out,dest))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['find','scan','build','complete','partial'])
    p.add_argument('directory',type=Path)
    p.add_argument('pages',nargs='*')
    for k in ('source','case','dest'):p.add_argument('--'+k,type=Path)
    a=p.parse_args()
    j=a.directory
    src=a.source or j/'original.pdf'
    job=a.case or j/'case.json'
    if a.action=='find':find(src,a.pages)
    elif a.action=='scan':scan(src,j/'pages',a.pages or ['1'])
    elif a.action=='build':draft(j,src,job)
    else:send(j,src,job,a.dest or j/'out',a.action)
