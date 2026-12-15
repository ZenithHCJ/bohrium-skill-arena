"""Translate a reviewed relation list into positioned nodes and port-bound connections."""
from ink import *
from collections import defaultdict
from itertools import pairwise
from heapq import heappush,heappop
import xml.etree.ElementTree as X
from decimal import Decimal

ID=r'[\w:]+(?:-[\w:]+)*'
END=rf'({ID})(?:\.([\w:+-]+))?'
SIG={'->':('指向',TEAL,'block'),'--':('无向',GRAY,'none'),'-|':('抑制',RED,'ERone'),'~':('相关',BLUE,'none'),'=>':('激活',TEAL,'block')}
def parse(j):
    a=j.a
    mat=read(j.file).splitlines()
    ref=read(a.source).splitlines() if a.source else mat
    sid=j.register(a.source) if a.source else 1
    nodes={};edges=[];zone='';defined=set()
    for i,line in enumerate(mat,1):
        ln=line.strip()
        if not ln or ln.startswith('#'):continue
        if ln.startswith('[') and ln.endswith(']'):
            zone=ln[1:-1].strip();continue
        rm=re.search(r'\s+@(\d+)\s*$',ln)
        if rm:ln=ln[:rm.start()].strip()
        n=int(rm[1]) if rm else i
        if (a.source and not rm) or not 1<=n<=len(ref) or not ref[n-1].strip():
            j.flag(i,'Check source line @N');continue
        why=dict(source=sid,line=n,quote=ref[n-1])
        data,_,desc=ln.partition('|');desc=desc.strip()
        # Parse the relation before splitting its caption. A bar can be part of the operator.
        m=re.fullmatch(END+r'\s+(\??(?:->|--|-\||~|=>))\s+'+END+r'(?:\s*\|\s*(.*))?',ln)
        if m:
            u,p,s,v,q,caption=m.groups()
            desc=(caption or '').strip()
            if u==v:
                j.flag(i,'Self-link needs an explicit loop drawing');continue
            key=(u,p,s,v,q,desc)
            if any(e['key']==key for e in edges):j.flag(i,'Repeated connection. Check the original.');continue
            for b in (u,v):nodes.setdefault(b,dict(label=b,group='',basis=why))
            edges.append(dict(key=key,src=u,dst=v,outlet=p or '',inlet=q or '',type=s.lstrip('?'),uncertain='?' in s,label=desc,basis=why))
            continue
        m=re.fullmatch(rf'({ID})\s*=\s*(.+)',data.strip())
        if not m or m[1] in defined:
            j.flag(i,'Use a unique ID = caption or two endpoints separated by a relation');continue
        b=m[1];defined.add(b)
        nodes[b]=dict(label=m[2].strip(),group=zone,basis=why)
        if desc:
            val=desc.replace('−','-')
            if val.lower() in ('na','n/a','缺测'):nodes[b]['value']='NA'
            elif re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)',val) and math.isfinite(float(val)):nodes[b]['value']=desc
            else:j.flag(i,'Number or NA expected after |')
    need(nodes,'No entries. Review line syntax.')
    for b,desc in nodes.items():
        if not any(b in [e['src'],e['dst']] for e in edges):j.r['review'].append('Check isolated object '+b)
    for u in edges:
        if u['type'] in ('-|','=>') and any(v['src']==u['src'] and v['dst']==u['dst'] and v['type'] in ('-|','=>') and v['type']!=u['type'] for v in edges):
            j.flag(u['key'][:5],'Both signs supplied. Check conditions.')
    return nodes,edges

def ranks(nodes,edges):
    # Collapse feedback for positioning only. Preserve the supplied direction in the file.
    pred={b:set() for b in nodes}
    for e in edges:
        if e['type'] in ['--','~'] or e['uncertain']:continue
        u,v=e['src'],e['dst']
        todo=[u];seen=set()
        while todo:
            x=todo.pop()
            if x not in seen:seen.add(x);todo.extend(pred[x])
        if v not in seen:pred[v].add(u)
    result={}
    while len(result)<len(nodes):
        for b in nodes:
            if b not in result and pred[b]<=result.keys():
                result[b]=max([result[k]+1 for k in pred[b]] or [0])
    return result

def route(src,end,rects,old):
    # A short orthogonal route on obstacle boundaries, with bend and crossing penalties.
    xs=sorted({src[0],end[0]}|{x for l,t,r,b in rects for x in (l,r)})
    ys=sorted({src[1],end[1]}|{y for l,t,r,b in rects for y in (t,b)})
    ix={x:i for i,x in enumerate(xs)};iy={y:i for i,y in enumerate(ys)}
    queue=[(0,src,0,())];visited=set()
    while queue:
        cost,p,d,history=heappop(queue)
        if (p,d) in visited: continue
        visited.add((p,d))
        if p==end:return list(history)+( [end] )
        x,y=p
        for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
            u,v=ix[x]+dx,iy[y]+dy
            if not(0<=u<len(xs) and 0<=v<len(ys)):continue
            z,w=xs[u],ys[v];nd=1 if dx else 2
            x1,x2=sorted([x,z]);y1,y2=sorted([y,w])
            if any(x1<r and x2>l and y1<b and y2>t for l,t,r,b in rects):continue
            score=cost+x2-x1+y2-y1+(26 if d and d!=nd else 0)
            for (a,b),(c,f) in old:
                if dx and a==c and x1<=a<x2 and min(b,f)<y<max(b,f):score+=76
                if dy and b==f and y1<=b<y2 and min(a,c)<x<max(a,c):score+=76
                if dx and b==f==y and max(a,c)>x1 and min(a,c)<x2:score+=190
                if dy and a==c==x and max(b,f)>y1 and min(b,f)<y2:score+=190
            if ((z,w),nd) not in visited:heappush(queue,(score,(z,w),nd,history+(p,)))
    raise ValueError('No open channel. Try another --move.')
def compress(pts):
    a=[]
    for p in pts:
        if a and p==a[-1]:continue
        if len(a)>1 and any(a[-2][d]==a[-1][d]==p[d] for d in (0,1)):a.pop()
        a.append(p)
    return a
def shape(g,id,txt,x,y,w,h,style):
    cell=X.SubElement(g,'mxCell',id=id,value=txt,vertex='1',parent='1',style=style)
    X.SubElement(cell,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
    return cell
def revise_svg(j):
    X.register_namespace('','http://www.w3.org/2000/svg')
    raw=read(j.file)
    need(not re.search(r'<!DOCTYPE|<!ENTITY|<script|foreignObject|@import|url\(\s*[^#]|(?:^|\s)on\w+=',raw,re.I),'Use a local, self-contained SVG without scripts or external resources')
    doc=X.fromstring(raw)
    need(doc.tag.split('}')[-1]=='svg','Expected SVG')
    for o in doc.iter():
        need(all(v.startswith('#') for k,v in o.attrib.items() if k.split('}')[-1]=='href'),'Use an SVG without external content')
    need(j.a.rename and not j.a.move,'For a simple SVG supply --rename ID=new_text, or edit the source relation list.')
    for arg in j.a.rename:
        uid,sep,replacement=arg.partition('=')
        hits=[t for g in doc.iter() if g.get('id')==uid for t in g.iter() if t.tag.split('}')[-1]=='text']
        if not sep or not replacement.strip() or len(hits)!=1 or len(hits[0]):
            j.flag(uid,'Select a unique simple text element or a group with one text element');continue
        item=hits[0]
        j.r['changes'].append(dict(id=uid,before=item.text,after=replacement))
        item.text=replacement
    need(j.r['changes'],'No unambiguous edit. Original SVG unchanged.')
    dest=j.out/'figure.svg'
    X.ElementTree(doc).write(dest,encoding='utf-8',xml_declaration=True)
    with fitz.open(dest) as f:
        px=f[0].rect.get_area()*(j.a.dpi/72)**2
        need(60<=j.a.dpi<=600 and 0<px<=32e6,'Adjust --dpi for the existing SVG.')
        with fitz.open('pdf',f.convert_to_pdf()) as check:
            check.save(j.out/'figure.pdf')
            pg=check[0]
            pg.get_pixmap(dpi=j.a.dpi).save(j.out/'figure.png')
            for m in j.r['changes']:
                if ''.join(m['after'].split()) not in ''.join(pg.get_text().split()):j.flag(m['id'],'Review text extraction and glyphs after SVG conversion')
    j.r['review'].append('Check the changed label, original line endings and font metrics in the target SVG editor.')

def render(j,kind):
    if kind==1 and j.file.suffix.lower()=='.svg':return revise_svg(j)
    a=j.a;nodes,edges=parse(j)
    if kind==3 and a.source:
        for e in edges:
            raw=e['basis']['quote']
            m=re.fullmatch(r'\s*([\w-]+?)\s*(激活|抑制)\s*([\w-]+)\s*[。.]?',raw)
            if m and {m[1],m[3]}=={e['src'],e['dst']}:
                if m[1]!=e['src'] or e['type']!={'激活':'=>','抑制':'-|'}[m[2]]:j.flag(e['basis']['line'],'Review the direction and sign against the original sentence.')
            if re.search(r'待验证|假设|可能|hypothes|possibly',raw,re.I) and not e['uncertain']:
                j.flag(e['basis']['line'],'Confirm the uncertainty marker against the original sentence.')
    if kind==4 and a.prior:
        j.register(a.prior)
        keys=('src','outlet','dst','inlet','type','uncertain','label')
        before=json.loads(read(a.prior))['evidence']
        def tags(records):return sorted(tuple(str(t.get(k)) for k in keys) for t in records if 'src' in t)
        need(tags(before),'Supply a prior result with connected objects')
        same=tags(before)==tags(edges)
        j.r['connections_unchanged']=same
        if not same:j.flag('connections','Ports, direction or line type changed. Reconcile the approved edits.')
    order=ranks(nodes,edges)
    for arg in a.move:
        b,_,pos=arg.partition('=')
        need(b in nodes and pos.isdecimal() and 1<=int(pos)<=40,'--move ID=column (1–40)')
        order[b]=int(pos)-1
        j.r['changes'].append(['column',b,int(pos)])
    for arg in a.rename:
        b,_,text=arg.partition('=')
        need(b in nodes and text.strip(),'--rename ID=new label')
        j.r['changes'].append(['label',b,nodes[b]['label'],text]);nodes[b]['label']=text
    for e in edges:
        if e['type'] in ('--','~') and order[e['src']]>=order[e['dst']] and not a.move:
            if not any(t['src']==e['dst'] and t['type'] not in ('--','~') for t in edges):order[e['dst']]=order[e['src']]+1
    cols=max(order.values())+1
    groups=list(dict.fromkeys(q['group'] for q in nodes.values()))
    degree=defaultdict(list)
    for e in edges:
        degree[e['src'],'R'].append(e);degree[e['dst'],'L'].append(e)
    maxdeg=max([1]+[len(t) for t in degree.values()])
    bw=184;bh=max(82,26+22*maxdeg,48+20*max(len(lines(x['label'],15,bw-20)) for x in nodes.values()))
    gap=110;pad=44;top=90
    values=[abs(float(x['value'].replace('−','-'))) for x in nodes.values() if x.get('value','NA')!='NA']
    scale=a.limit if a.limit is not None else max(values or [0]) or 1
    colored=any('value' in x for x in nodes.values())
    need(scale>0 and math.isfinite(scale) and max(values or [0])<=scale,'Use a positive symmetric limit covering every value')
    def color(z):
        if z is None:return '#FFFFFF'
        if z=='NA':return '#DFE5E9'
        v=float(z.replace('−','-'))
        return mix('#FFFFFF','#F6A37C' if v<0 else '#77B6E5',abs(v)/scale)
    bands=[]
    for gi,group in enumerate(groups):
        slots=defaultdict(list)
        for b,v in nodes.items():
            if v['group']==group:slots[order[b]].append(b)
        rows=max(map(len,slots.values()))
        ht=rows*(bh+52)+18
        bands.append((group,top,ht))
        for col,ids in slots.items():
            for idx,b in enumerate(ids):
                x=pad+(bw+gap)*col;y=top+32+idx*(bh+52)+round((rows-len(ids))*(bh+52)/2)
                nodes[b].update(x=x,y=y,color=color(nodes[b].get('value')))
        top+=ht+12
    w=max(680,cols*(bw+gap)-gap+2*pad)
    if cols<3:
        for b in nodes.values():b['x']+=(w-(cols*(bw+gap)-gap+2*pad))//2
    cap=max([1]+[len(lines(e['label'],12,w-300)) for e in edges])
    lh=19*cap+13
    h=top+64+len(edges)*lh+(51 if colored else 0)
    need(w<=10000 and h<=10000,'Split the diagram by panel before rendering')
    s=Ink(w,h)
    mx=X.Element('mxfile');g=X.SubElement(X.SubElement(X.SubElement(mx,'diagram',name='Diagram'),'mxGraphModel',pageWidth=str(w),pageHeight=str(h)),'root')
    X.SubElement(g,'mxCell',id='0');X.SubElement(g,'mxCell',id='1',parent='0')
    def title(key,txt,x,y,pt,c=INK):
        s.text(x,y,txt,pt,c,bold=True)
        shape(g,key,txt,x,y-pt,w-x-12,pt+8,f'text;align=left;fontSize={pt};fontColor={c};fontStyle=1;')
    s.group('title');s.box(20,20,5,31,TEAL)
    heading=a.title or j.file.stem
    title('title',heading,36,45,fit(heading,23,w-74))
    for i,(group,y,ht) in enumerate(bands):
        s.group('lane-'+str(i))
        bg=PALE if i%2==0 else '#F1F4FA'
        s.box(14,y,w-28,ht,bg)
        shape(g,'lane'+str(i),group,14,y,w-28,ht,f'rounded=0;strokeColor=none;fillColor={bg};align=left;verticalAlign=top;spacing=6;fontSize=13;fontColor={GRAY};')
        if group:s.text(26,y+20,group,13,GRAY,bold=True)
    rects=[(n['x']-26,n['y']-13,n['x']+bw+26,n['y']+bh+13) for n in nodes.values()]
    old=[]
    def port(e,side):
        b=e['src' if side=='R' else 'dst'];node=nodes[b]
        others=degree[b,side]
        frac=(next(i for i,t in enumerate(others) if t is e)+1)/(len(others)+1)
        return node['x']+(bw if side=='R' else 0),node['y']+round(bh*frac)
    for i,e in enumerate(edges,1):
        u,v=e['src'],e['dst']
        x,y=port(e,'R');z,t=port(e,'L')
        pts=compress([(x,y)]+route((x+26,y),(z-26,t),rects,old)+[(z,t)])
        old.extend(pairwise(pts))
        name,c,arrow=SIG[e['type']]
        if kind==4 and order[u]>order[v]:c='#A44526'
        e['color']=c
        s.group('link-'+str(i));s.poly(pts,c,1.8,e['uncertain'])
        if arrow=='block':s.poly([(z-8,t-4),(z,t),(z-8,t+4)],c,1,fill=True)
        if arrow=='ERone':s.poly([(z-2,t-7),(z-2,t+7)],c,2.6)
        s.dot(x+12,y,8,c);s.text(x+12,y+3.4,str(i),9,'#FFFFFF','center')
        y1=(y-nodes[u]['y'])/bh;y2=(t-nodes[v]['y'])/bh
        sty=f'edgeStyle=none;exitX=1;exitY={y1};entryX=0;entryY={y2};strokeWidth=2;strokeColor={c};endArrow={arrow};dashed={int(e["uncertain"])};jumpStyle=arc;'
        conn=X.SubElement(g,'mxCell',id='e'+str(i),edge='1',source='n-'+u,target='n-'+v,parent='1',value=str(i),style=sty,**{'data-out':e['outlet'],'data-in':e['inlet'],'data-kind':e['label'] or name})
        ar=X.SubElement(X.SubElement(conn,'mxGeometry',relative='1',**{'as':'geometry'}),'Array',**{'as':'points'})
        for ax,ay in pts[1:-1]:X.SubElement(ar,'mxPoint',x=str(ax),y=str(ay))
        e['path']=pts
        j.record('link-'+str(i),**{k:v for k,v in e.items() if k!='key'})
    for b,v in nodes.items():
        x,y=v['x'],v['y'];val=v.get('value');s.group('n-'+b)
        s.box(x,y,bw,bh,v['color'],TEAL,1.35)
        named=v['label']!=b and not re.search(r'(?<![A-Za-z0-9_])'+re.escape(b)+r'(?![A-Za-z0-9_])',v['label'])
        label=lines(v['label'],15,bw-20)
        if val is not None:label+=['缺测' if val=='NA' else val]
        for ix,txt in enumerate(label):s.text(x+bw/2,y+bh/2+5+(ix-(len(label)-1)/2)*20,txt,15,INK,'center',ix==0)
        if named:
            s.group('key-'+b)
            s.text(x+8,y+14,b,fit(b,10,bw-15),GRAY)
        shape(g,'n-'+b,((b+'\n') if named else '')+'\n'.join(label),x,y,bw,bh,f'whiteSpace=wrap;strokeColor={TEAL};fillColor={v["color"]};fontSize=15;fontColor={INK};')
        j.record('n-'+b,**v)
    cy=top+19
    s.group('legend')
    if colored:
        vlabels=[x['value'] for x in nodes.values() if x.get('value','NA')!='NA']
        places=min(8,max([0]+[len(x.split('.')[-1]) for x in vlabels if '.' in x]))
        fmt=f'{scale:.{places}f}' if float(f'{scale:.{places}f}')==scale else str(scale)
        caption=f'{a.unit or "数值"}     −{fmt}     /     0     /     +{fmt}      灰色 = 缺测'
        title('scale',caption,225,cy+3,13)
        for k in range(72):
            bg=color(str(scale*(k/35.5-1)))
            s.box(26+k*2.5,cy-11,3.3,15,bg)
            shape(g,'scale'+str(k),'',26+k*2.5,cy-11,2.55,15,'strokeColor=none;fillColor='+bg+';')
        j.r['scale']={'limits':[-scale,scale],'unit':a.unit,'zero':'#FFFFFF','missing':'#DFE5E9'}
        cy+=51
    title('legend','连接清单     交叉处不连接'+('     虚线表示待验证' if any(e['uncertain'] for e in edges) else ''),26,cy,13,GRAY)
    cy+=30
    for i,e in enumerate(edges,1):
        u,p,typ,v,q,lab=e['key'];name,c,arrow=SIG[e['type']];c=e['color']
        op={'~':'∼','--':'—','-|':'-|'}.get(e['type'],'→')
        link=f'{u}{"."+p if p else ""}  {op}  {v}{"."+q if q else ""}'
        words=('待验证  ' if e['uncertain'] else '')+(lab if e['type']=='->' and lab else '  '.join(t for t in (name,lab) if t and not(t==lab==name)) or name)
        s.text(27,cy,str(i).zfill(2),12,c,bold=True);s.text(62,cy,link,fit(link,13,190,8),INK)
        s.block(269,cy,words,w-300,12,c)
        shape(g,'legend'+str(i),f'{i}     {link}       {words}',24,cy-16,w-48,lh,f'text;align=left;whiteSpace=wrap;fontSize=13;fontColor={c};')
        cy+=lh
    X.ElementTree(mx).write(j.out/'figure.drawio',encoding='utf-8',xml_declaration=True)
    j.r['objects']=len(nodes);j.r['connections']=len(edges)
    s.export(j)

def main(kind):
    p=parser({1:'Draw grouped schematics',3:'Draw signed relation maps',4:'Connect labeled device ports'}[kind])
    p.add_argument('--source',type=Path);p.add_argument('--unit',default='')
    p.add_argument('--limit',type=float);p.add_argument('--dpi',type=int,default=200)
    for k in ('move','rename'):p.add_argument('--'+k,action='append',default=[])
    if kind==4:p.add_argument('--prior',type=Path)
    run(p,lambda j:render(j,kind))
