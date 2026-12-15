"""Edit native, flat, rectangular draw.io schematics without replacing unrelated cells."""
from pathlib import Path
import sys,json,math,heapq,itertools,shutil,hashlib,re
import xml.etree.ElementTree as ET
import pymupdf as pdf
from native import embed,inspect
from optics import require,sub
from quick import read,dump
from resolve import decide
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def style(e):return dict(v.split('=',1) for v in e.get('style','').split(';') if '=' in v)
def box(e):return tuple(float(e.find('mxGeometry').get(z)) for z in ('x','y','width','height'))
def ports(e,nodes):
    s=style(e)
    for side,role in [('exit','source'),('entry','target')]:
        x,y,w,h=nodes[e.get(role)]
        a,b=[float(s[side+t]) for t in 'XY']
        require(0<=a<=1 and 0<=b<=1 and (a in (0,1) or b in (0,1)),'Invalid port')
        yield (x+a*w,y+b*h),((-1 if a==0 else 1) if a in (0,1) else 0,0 if a in (0,1) else (-1 if b==0 else 1))
def clear(p,q,boxes,tracks):
    u,v=p; x,y=q
    if p==q or u!=x and v!=y:return False
    for a,b,w,h in boxes:
        if max(x,u)>a and min(x,u)<a+w and max(v,y)>b and min(v,y)<b+h:return False
    for (a,b),(c,d) in tracks:
        if u==x==a==c and min(max(v,y),max(b,d))>max(min(v,y),min(b,d)):return False
        if v==y==b==d and min(max(u,x),max(a,c))>max(min(u,x),min(a,c)):return False
    return True

def pathfind(e,nodes,size,tracks):
    (s,sd),(t,td)=ports(e,nodes)
    obstacles=[(x-6,y-6,w+12,h+12) for x,y,w,h in nodes.values()]
    for pad in (24,14,9):
        start=tuple(a+pad*b for a,b in zip(s,sd));goal=tuple(a+pad*b for a,b in zip(t,td))
        axes=[]
        for i,limit in enumerate(size):
            values={start[i],goal[i],12,limit-12,(start[i]+goal[i])/2}
            for r in obstacles:values.update((r[i]-6,r[i]+r[2+i]+6))
            axes.append(sorted(v for v in values if 4<=v<=limit-4))
        if not all(start[i] in axes[i] and goal[i] in axes[i] for i in (0,1)):continue
        queue=[(0,start,int(sd[1]!=0),[start])];best={}
        while queue:
            cost,p,prev,chain=heapq.heappop(queue)
            if best.get((p,prev),float('inf'))<=cost:continue
            best[p,prev]=cost
            if p==goal:
                pts=[]
                for v in [s]+chain+[t]:
                    while len(pts)>1 and any(pts[-2][i]==pts[-1][i]==v[i] for i in (0,1)):pts.pop()
                    pts.append(v)
                if all(clear(a,b,nodes.values(),tracks) for a,b in zip(pts,pts[1:])):return pts
                continue
            for axis in [0,1]:
                vals=axes[axis]
                for j in (vals.index(p[axis])-1,vals.index(p[axis])+1):
                    if not 0<=j<len(vals):continue
                    q=list(p);q[axis]=vals[j];q=tuple(q)
                    if not clear(p,q,obstacles,tracks):continue
                    extra=sum(65 for a,b in tracks if min(a[axis],b[axis])==max(a[axis],b[axis]) and min(p[axis],q[axis])<a[axis]<=max(p[axis],q[axis]) and min(a[1-axis],b[1-axis])<p[1-axis]<max(a[1-axis],b[1-axis]))
                    heapq.heappush(queue,(cost+math.dist(p,q)+extra+35*(prev!=axis),q,axis,chain+[q]))
    raise ValueError('No clear normal route '+e.get('id'))

def amend(src,out,req):
    tree=ET.parse(src)
    model=tree.find('.//mxGraphModel')
    require(model is not None and len(tree.findall('.//mxGraphModel'))==1,'Need one uncompressed diagram')
    size=[int(model.get(k)) for k in ('pageWidth','pageHeight')]
    require(min(size)>0 and math.prod(size)<11500000,'Check canvas')
    cells={e.get('id'):e for e in model.iter('mxCell')}
    require(len(cells)==len(list(model.iter('mxCell'))),'Duplicate ID')
    before={k:ET.tostring(v) for k,v in cells.items()}
    vertices={k:e for k,e in cells.items() if e.get('vertex')=='1'}
    edges={k:e for k,e in cells.items() if e.get('edge')=='1'}
    changes=[];moved=set()
    for op in ['labels','fills','move']:
        for k,target in req.get(op,{}).items():
            e=vertices[k]
            if op=='labels':
                old=e.get('value'); e.set('value',target)
            elif op=='fills':
                old=style(e)['fillColor']
                require(re.fullmatch('#[0-9a-fA-F]{6}',target),'Expected hex color')
                e.set('style',e.get('style').replace('fillColor='+old,'fillColor='+target))
            else:
                old=list(box(e)[:2])
                if old!=target:
                    moved.add(k)
                    for f,v in zip('xy',target,strict=True):e.find('mxGeometry').set(f,str(v))
            changes.append(dict(id=k,operation=op,before=old,after=target))
    nodes={k:box(e) for k,e in vertices.items()}
    for k,(x,y,w,h) in nodes.items():
        require(not vertices[k].get('parent') in vertices and vertices[k].find('mxGeometry').get('relative')!='1','Nested vertices need custom rendering')
        require(0<=x<x+w<=size[0] and 0<=y<y+h<=size[1],'Outside canvas '+k)
        for m,(a,b,r,l) in nodes.items():
            require(k==m or x>=a+r or a>=x+w or y>=b+l or b>=y+h,'Overlapping nodes')
    impacted={k for k,e in edges.items() if moved.intersection((e.get('source'),e.get('target')))}
    paths={};tracks=[]
    for k in sorted(edges,key=lambda z:z in impacted):
        e=edges[k];g=e.find('mxGeometry')
        (s,sd),(t,td)=ports(e,nodes)
        if k in impacted:
            pts=pathfind(e,nodes,size,tracks)
            a=g.find("Array[@as='points']")
            old=[] if a is None else [p.attrib.copy() for p in a]
            if a is not None:g.remove(a)
            if len(pts)>2:
                a=sub(g,'Array',**{'as':'points'})
                for x,y in pts[1:-1]:sub(a,'mxPoint',x=x,y=y)
            changes.append(dict(id=k,operation='reconnect',before=old,after=pts[1:-1]))
        else:pts=[s]+[(float(p.get('x')),float(p.get('y'))) for p in g.findall("Array[@as='points']/mxPoint")]+[t]
        for p,q in zip(pts,pts[1:]):
            require(clear(p,q,nodes.values(),tracks),'Blocked or shared track '+k)
            tracks.append((p,q))
        for p,q,d in [(s,pts[1],sd),(t,pts[-2],td)]:require(sum((b-a)*v for a,b,v in zip(p,q,d))>0,'Reversed terminal '+k)
        paths[k]=pts
    allowed=impacted|{c['id'] for c in changes}
    require(all(before[k]==ET.tostring(e) for k,e in cells.items() if k not in allowed),'Unexpected scope')
    tree.write(out/'figure.drawio',encoding='utf-8',xml_declaration=True)
    render(out,vertices,edges,paths,size)
    return changes,sorted(impacted),[k for k in cells if before[k]==ET.tostring(cells[k])]

def render(out,nodes,edges,paths,size):
    w,h=size
    svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(w),height=str(h),viewBox=f'0 0 {w} {h}')
    doc=pdf.open();page=doc.new_page(width=w,height=h)
    def rgb(c):return [n/255 for n in bytes.fromhex(c[1:])]
    for k,e in nodes.items():
        x,y,a,b=box(e);s=style(e);g=sub(svg,'g',id=k)
        require(not any(v in e.get('style','') for v in ('ellipse','rhombus','image=','rounded=1','rotation=','shape=')),'Unsupported shape '+k)
        c=s.get('strokeColor','#000000');fill=s.get('fillColor','#FFFFFF');lw=float(s.get('strokeWidth',1))
        sub(g,'rect',x=x,y=y,width=a,height=b,fill=fill,stroke=c,**{'stroke-width':lw})
        page.draw_rect((x,y,x+a,y+b),fill=rgb(fill),color=rgb(c),width=lw)
        t=e.get('value','')
        if not t:continue
        require('<' not in t and '\n' not in t,'Use plain labels')
        bold=s.get('fontStyle')=='1';key,face=embed(page,t,bold)
        fs=float(s.get('fontSize',12));tc=s.get('fontColor','#000000');length=face.text_length(t,fontsize=fs)
        require(length<=a-4,'Text too wide '+k)
        u=x+(a-length)/2;v=y+b/2+fs*.34
        sub(g,'text',x=u,y=v,fill=tc,**{'font-size':fs,'font-family':'Arial, sans-serif','font-weight':700 if bold else 400}).text=t
        page.insert_text((u,v),t,fontsize=fs,fontname=key,color=rgb(tc))
    for k,e in edges.items():
        pts=paths[k];s=style(e);c=s.get('strokeColor','#000000');lw=float(s.get('strokeWidth',1))
        require(not e.get('value') and s.get('endArrow')=='block' and s.get('dashed','0')=='0','Need solid block arrows without edge labels')
        g=sub(svg,'g',id=k,**{'data-source':e.get('source'),'data-target':e.get('target')})
        (u,v),(x,y)=pts[-2:];r=math.hypot(x-u,y-v);dx,dy=(x-u)/r,(y-v)/r
        length=min(10,.85*r);half=min(4,.45*length)
        head=[(x,y),(x-length*dx+half*dy,y-length*dy-half*dx),(x-length*dx-half*dy,y-length*dy+half*dx)]
        for tag,seq in [('polyline',pts),('polygon',head)]:
            arrow=tag=='polygon'
            sub(g,tag,points=' '.join(f'{p},{q}' for p,q in seq),fill=c if arrow else 'none',stroke=c,**{'stroke-width':1 if arrow else lw})
            page.draw_polyline(seq,color=rgb(c),fill=rgb(c) if arrow else None,width=1 if arrow else lw,closePath=arrow)
    ET.ElementTree(svg).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    doc.subset_fonts();doc.save(out/'figure.pdf',garbage=4,deflate=True);doc.close()
    with pdf.open(out/'figure.pdf') as doc:
        doc[0].get_pixmap(matrix=pdf.Matrix(2,2)).save(out/'figure.png')
        doc[0].get_pixmap().save(out/'review.png')
    inspect(out)

def mark_pdf(src,dst,mark):
    page=int(mark['page'])-1
    with pdf.open(src) as doc:
        p=doc[page]
        if mark.get('text'):
            hits=p.search_for(mark['text'],clip=pdf.Rect(mark['clip']) if mark.get('clip') else p.rect)
            require(len(hits)==1,'Use a tighter clip or inspect image and provide rect')
            rect=hits[0]+(-2,-2,2,2)
            mark['rect']=list(rect)
        else:rect=pdf.Rect(mark['rect'])
        require(page>=0 and not p.rotation and p.rect.contains(rect) and not rect.is_empty,'Check page or rectangle')
        require(mark['note'].strip() and re.fullmatch('#[0-9a-fA-F]{6}',mark['color']),'Supply note and hex color')
        key=mark.get('key','Review')
        old=[(g.number,a.xref,a.type[1]) for g in doc for a in g.annots() if a.info.get('subject')==key]
        require(len(old)<=1 and all(t=='Square' for _,_,t in old),'Ambiguous old annotation')
        if old:
            n,ref,_=old[0]
            prev=p if n==page else doc[n]
            prev.delete_annot(prev.load_annot(ref))
        annot=p.add_rect_annot(rect)
        annot.set_info(subject=key,content=mark['note'])
        annot.set_colors(stroke=tuple(n/255 for n in bytes.fromhex(mark['color'].lstrip('#'))))
        annot.set_border(width=1.4);annot.update()
        doc.save(dst,garbage=0)
    with pdf.open(src) as before,pdf.open(dst) as after:
        require(len(before)==len(after),'Page count')
        for a,b in zip(before,after):
            require(a.rect==b.rect and a.read_contents()==b.read_contents(),'PDF page changed')
        for n in {page,*[v[0] for v in old]}:
            require(before[n].get_pixmap(annots=False).digest==after[n].get_pixmap(annots=False).digest,'Underlying graphic changed')
        after[page].get_pixmap().save(dst.parent/'marked-preview.png')
        area=(rect+(-20,-20,20,20))&after[page].rect
        after[page].get_pixmap(clip=area,matrix=pdf.Matrix(3,3)).save(dst.parent/'detail.png')

def run(spec,out):
    spec,out=Path(spec),Path(out)
    job=read(spec);base=spec.parent
    history=read(base/job['prior']) if job.get('prior') else {}
    if history:
        parent=(base/job['prior']).parent
        src=parent/'figure.drawio'
        original=parent/'marked.pdf' if 'marked.pdf' in history['digests'] else base/job['paper']
    else:src=base/job['diagram'];original=base/job['paper']
    if history:
        for p in [src]+([original] if 'marked.pdf' in history['digests'] else []):
            require(history['digests'][p.name]==sha(p),'Prior artifact mismatch '+p.name)
        if 'marked.pdf' not in history['digests']:
            require(sha(original)==history['sources'][1]['sha256'],'Unexpected paper change')
    rows=[]
    if job.get('inherit'):
        require(history,'Need prior for inheritance')
        for item in history['decisions']:
            rows.extend({k:v[k] for k in ('id','entity','parameter','context','value','unit','source','rank')} for v in item['records'])
        for key in ['evidence','limitations']:
            job[key]=history.get(key,[])+job.get(key,[])
    for fields in job.get('records',[]):
        if isinstance(fields,str):fields=fields.split('|')
        row=dict(zip(('id','entity','parameter','context','value','unit','source','rank'),map(str,fields),strict=True))
        rows.append(row)
    decisions=decide(rows) if rows else []
    out.mkdir(parents=True,exist_ok=False)
    changes,affected,unchanged=amend(src,out,job)
    files=['figure.'+ext for ext in ('drawio','svg','pdf','png')]
    if job.get('mark'):
        mark_pdf(original,out/'marked.pdf',job['mark'])
        files.append('marked.pdf')
        changes.append(dict(operation='annotation',**job['mark']))
    elif history and 'marked.pdf' in history['digests']:
        shutil.copyfile(original,out/'marked.pdf')
        files.append('marked.pdf')
    report=dict(case_id=job['case_id'],status='partial',sources=[dict(file=p.name,sha256=sha(p)) for p in (src,original)],
        evidence=job.get('evidence',[]),decisions=decisions,affected=affected,unchanged=unchanged,
        changes=changes,history=history.get('history',[])+([dict(case_id=history['case_id'],changes=history['changes'],decisions=history['decisions'],report_sha256=sha(base/job['prior']))] if history else []),
        checks=['Native port fractions, directions, obstacle clearance, scope, XML, embedded fonts and PDF/PNG render']+
        (['PDF page contents and unannotated target render unchanged'] if job.get('mark') else []),
        limitations=job.get('limitations',[]),artifacts=files,digests={k:sha(out/k) for k in files})
    report['original_sources']=history.get('original_sources',history.get('sources',report['sources']))
    report['parameter_audit']=[]
    for group in decisions:
        report['parameter_audit'].append(dict(entity=group['entity'],parameter=group['parameter'],context=group['context'],
            equivalent=[v['id'] for v in group['records'] if group['status']=='selected' and v['id'] not in group['conflicts']],
            unresolved=group['status']=='unresolved',dissent=group['conflicts']))
    dump(out/'result.json',report)
    print('Review',out,'affected',affected,[(z['parameter'],z['context'],z['status'],z['selected'],z['unit']) for z in decisions])

def publish(out,dest):
    out,dest=Path(out),Path(dest)
    r=read(out/'result.json')
    for f in r['artifacts']:
        require(Path(f).name==f and sha(out/f)==r['digests'][f],'Changed artifact')
    require(not dest.exists() or not any(dest.iterdir()),'Need empty destination')
    dest.mkdir(parents=True,exist_ok=True)
    for f in r['artifacts']:shutil.copyfile(out/f,dest/f)
    r['status']='complete';r['checks'].append('Author confirmed visual and source review')
    dump(dest/'result.json',r)
if __name__=='__main__':
    mode,a,b=sys.argv[1:]
    {'build':run,'complete':publish}[mode](a,b)
