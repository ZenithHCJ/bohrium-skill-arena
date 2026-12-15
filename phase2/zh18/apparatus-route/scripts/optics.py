"""Editable optical diagrams from a short line-based plan. See references/optics.md."""
import sys, math, json, hashlib, re
from pathlib import Path
import xml.etree.ElementTree as ET
import pymupdf as pdf
import symbols

INK='#16364C'
COLORS=dict(beam='#1263B1',pump='#047857',signal='#A23868',idler='#6940AF',local='#B9540B',control='#445569',data='#20757A')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def attr(**kw):return {k:str(v) for k,v in kw.items()}
def sub(container,tag,**kw):return ET.SubElement(container,tag,attr(**kw))
def intersection(a,b,p,q):
    def sub2(x,y):return x[0]-y[0],x[1]-y[1]
    def cross(x,y):return x[0]*y[1]-x[1]*y[0]
    u,v,h=sub2(b,a),sub2(q,p),sub2(p,a)
    den=cross(u,v)
    if abs(den)<1e-7:
        if abs(cross(h,u))<1e-7:
            axis=int(abs(u[1])>abs(u[0]))
            left,right=sorted((a[axis],b[axis]))
            lo,hi=sorted((p[axis],q[axis]))
            if min(right,hi)-max(left,lo)>1:return 'overlap'
        return None
    t,r=cross(h,v)/den,cross(h,u)/den
    if 0<t<1 and 0<r<1:return (a[0]+t*u[0],a[1]+t*u[1])
    return None

COLORS.update(flow='#1263B1',recycle='#047857',waste='#9B421F',mount='#64748B',
              nextStep='#1263B1',accept='#047857',reject='#AA3827',retry='#6940AF',option='#A23868')
def parse(plan):
    palette=COLORS.copy()
    nodes={}; chains=[]; notes=[]; tags=[]; region=''; title=''
    for raw in plan.splitlines():
        line=raw.strip()
        if not line or line.startswith('#'):continue
        op,_,tail=line.partition(' ')
        if op=='@': region=tail
        elif op in ('%','^'):
            x,y,name=tail.split(maxsplit=2)
            require(region,'Set tag region')
            tags.append((float(x),float(y),('§ ' if op=='^' else '')+name,region))
        elif op=='!': title=tail
        elif op=='?': notes.append(tail)
        elif op=='$':
            key,c=tail.split()
            require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,15}',key) and re.fullmatch('#[0-9A-Fa-f]{6}',c) and key not in nodes,'Invalid path color')
            palette[key]=c
        elif op in palette:chains.append((op,tail.split(),region))
        else:
            require(region and op not in nodes and re.fullmatch('[A-Za-z][A-Za-z0-9_]*',op),'Check region or ID '+op)
            kind,x,y,label=tail.split(maxsplit=3)
            kind,_,side=kind.partition(':')
            require(side in ('','T','B','L','R'),'Bad side '+op)
            symbols.glyph(kind)
            fields=[part.strip() for part in label.split(' | ')]
            require(all(fields),'Empty label '+op)
            nodes[op]=dict(symbol=kind,x=float(x)*144,y=float(y)*110,label=fields[0],details=fields[1:],side=side,region=region)
    require(nodes and chains and title,'Supply title, nodes and paths')
    bound=[]
    for x,y,s,ref in tags:
        if s.startswith('['):
            key,sep,content=s[1:].partition('] ')
            require(sep and key in nodes and content.strip(),'Unknown annotation owner '+key)
            s=nodes[key]['label']+' · '+content
        bound.append((x,y,s,ref))
    return title,nodes,chains,notes,bound,palette

def render(plan,source,out,spread=False,bindings=None,type_scale=1):
    plan,source,out=map(Path,(plan,source,out))
    title,nodes,chains,notes,tags,palette=parse(plan.read_text(encoding='utf-8-sig'))
    # Fit return paths and annotations as well as equipment. Keep title and key clear.
    points=[(n['x'],n['y']) for n in nodes.values()]
    points.extend((144*x,110*y) for x,y,_,_ in tags)
    for _,seq,_ in chains:
        for token in seq:
            if ',' in token:
                x,y=map(float,token.split(','))
                points.append((144*x,110*y))
    require(all(math.isfinite(v) for pair in points for v in pair),'Non-finite coordinate')
    X=120-min(x for x,y in points); Y=100-min(y for x,y in points)
    extra=max(len(n['details']) for n in nodes.values())
    if extra:X+=60;Y+=extra*18
    for n in nodes.values():n['x']+=X;n['y']+=Y
    W=max(x for x,y in points)+X+120
    H=max(y for x,y in points)+Y+112
    if extra:W+=60;H+=extra*18
    require(W<4800 and H<3600,'Use grid coordinates')
    svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox=f'0 0 {W} {H}',width=str(W),height=str(H))
    mx=ET.Element('mxfile')
    root=sub(sub(sub(mx,'diagram',name=title),'mxGraphModel',pageWidth=W,pageHeight=H),'root')
    sub(root,'mxCell',id='0');sub(root,'mxCell',id='1',parent='0')
    def box(k,x,y,w,h,style,label='',parent='1'):
        cell=sub(root,'mxCell',id=k,vertex=1,parent=parent,style=style,value=label)
        sub(cell,'mxGeometry',x=x-w/2,y=y-h/2,width=w,height=h,**{'as':'geometry'})
    doc=pdf.open();page=doc.new_page(width=W,height=H)
    def rgb(c):return tuple(v/255 for v in bytes.fromhex(c[1:]))
    def line(group,pts,c,width=2,dash=False,fill=False):
        a=sub(group,'polygon' if fill else 'polyline',points=' '.join(f'{x:.3f},{y:.3f}' for x,y in pts),
              stroke=c,fill=c if fill else 'none',**{'stroke-width':width,'stroke-linejoin':'round'})
        if dash:a.set('stroke-dasharray','6 4')
        page.draw_polyline(pts,color=rgb(c),width=width,dashes='[6 4] 0' if dash else None,fill=rgb(c) if fill else None,closePath=fill)
    fonts={}
    anchors={}
    def font(t):
        for key,name in [('Latin','helv'),('World','cjk')]:
            if key not in fonts:fonts[key]=pdf.Font(name)
            f=fonts[key]
            if all(f.has_glyph(ord(ch)) for ch in t):return key,f
        raise ValueError('Missing font coverage for '+t)
    def length(t,size):return font(t)[1].text_length(t,fontsize=size)
    require(1<=type_scale<=1.5,'Type scale must be 1 to 1.5')
    label_size=round(14*type_scale)
    detail_size=round(13*type_scale)
    leading=detail_size+5
    def text(k,x,y,t,size,parent='1',dx=0,dy=0):
        width=length(t,size)
        require(x-width/2>0 and x+width/2<W,'Label too wide '+k)
        sub(svg,'text',id=k,x=x,y=y+size*.34,fill=INK,**{'font-size':size,'font-family':'Arial, sans-serif','text-anchor':'middle'}).text=t
        family,face=font(t)
        page.insert_font(fontname=family,fontbuffer=face.buffer)
        page.insert_text((x-width/2,y+size*.34),t,fontname=family,fontsize=size,color=rgb(INK))
        anchors[k]=dict(text=t,x=x,y=y,baseline=y+size*.34,width=width,size=size,parent=parent)
        box(k,x-dx,y-dy,width+8,size+6,f'text;align=center;verticalAlign=middle;whiteSpace=nowrap;fontSize={size};fontColor={INK};strokeColor=none;fillColor=none;',t,parent)
    text('opt-title',W/2,28,title,round(19*type_scale))
    edges={}; tracks=[]; crossings=[]; warnings=[]; used=set()
    def pos(k):return nodes[k]['x'],nodes[k]['y']
    def port(a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        r=max(abs(dx),abs(dy))
        require(r>23,'Degenerate segment')
        return a[0]+22*dx/r,a[1]+22*dy/r
    direct={(a,b) for _,seq,_ in chains for a,b in zip(seq,seq[1:]) if a in nodes and b in nodes}
    for kind,seq,region in chains:
        require(region and len(seq)>1 and seq[0] in nodes and seq[-1] in nodes,'Check path '+str(seq))
        a=seq[0];via=[]
        for b in seq[1:]:
            if ',' in b:
                x,y=map(float,b.split(','))
                require(12<X+144*x<W-12 and 50<Y+110*y<H-52,'Bend outside drawing '+b)
                via.append((144*x+X,110*y+Y));continue
            require(b in nodes and b!=a,'Bad endpoint '+b)
            k='ray-'+str(len(edges)+1)
            if not via and (b,a) in direct:
                x,y=pos(a);u,v=pos(b)
                dx,dy=u-x,v-y
                r=math.hypot(dx,dy)
                require(r>0,'Coincident centers')
                via=[(x+dx*t-dy/r*10,y+dy*t+dx/r*10) for t in (.36,.64)]
            pts=[pos(a),*via,pos(b)]
            pts[0],pts[-1]=port(pts[0],pts[1]),port(pts[-1],pts[-2])
            adjusted=False
            if spread and via and kind not in ('beam','idler','pump','signal','local'):
                # Separate collinear tracks sharing a port by shifting one orthogonal leg.
                for end in [0,-1]:
                    seqpts=pts if end==0 else pts[::-1]
                    start,turn,nxt=seqpts[:3]
                    if not any(intersection(start,turn,p,q)=='overlap' for _,p,q in tracks):continue
                    axis=0 if start[0]==turn[0] else 1 if start[1]==turn[1] else None
                    if axis is None or turn[1-axis]!=nxt[1-axis]:continue
                    sign=1 if nxt[axis]>turn[axis] else -1
                    for amount in (14*sign,-14*sign):
                        proposal=list(seqpts)
                        for idx in (0,1):
                            point=list(proposal[idx])
                            point[axis]+=amount
                            proposal[idx]=tuple(point)
                        if math.dist(proposal[1],nxt)<20:continue
                        if any(intersection(u,v,p,q) for u,v in zip(proposal[:2],proposal[1:3]) for _,p,q in tracks):continue
                        pts=proposal if end==0 else proposal[::-1]
                        via=pts[1:-1]
                        adjusted=True
                        break
            require(all(4<x<W-4 and 48<y<H-48 for x,y in pts),'Bend outside page '+k)
            require(math.dist(pts[-1],pts[-2])>12,'Allow arrow space '+k)
            edges[k]=dict(source=a,target=b,color=palette[kind],kind=kind,points=pts,region=region)
            if adjusted:edges[k]['spread']=True
            c=palette[kind];dash=kind in ('data','control')
            for u,v in zip(pts,pts[1:]):
                for prev,p,q in tracks:
                    point=intersection(u,v,p,q)
                    if point is None:continue
                    if point=='overlap':
                        warnings.append('Shared segment '+prev+' '+k)
                        continue
                    if min(math.dist(point,z) for z in (p,q,u,v))<12:
                        warnings.append('Crossing near corner '+prev+' '+k)
                        continue
                    crossings.append(dict(over=k,under=prev,at=point))
                    x,y=point
                    line(sub(svg,'g',id='gap-'+str(len(crossings))),[(x-4,y),(x+4,y)],'#FFFFFF',8)
            g=sub(svg,'g',id=k);line(g,pts,c,2.3,dash)
            (u,v),(x,y)=pts[-2:];r=math.hypot(x-u,y-v);dx=(x-u)/r;dy=(y-v)/r
            line(g,[(x,y),(x-10*dx+4*dy,y-10*dy-4*dx),(x-10*dx-4*dy,y-10*dy+4*dx)],c,1,fill=True)
            style=f'edgeStyle=none;jumpStyle=gap;jumpSize=9;endArrow=block;endFill=1;strokeWidth=2.3;strokeColor={c};dashed={int(dash)};'
            for z,p,q in [('exit',pts[0],pos(a)),('entry',pts[-1],pos(b))]:
                style+=f'{z}X={.5+(p[0]-q[0])/44};{z}Y={.5+(p[1]-q[1])/44};{z}Perimeter=0;'
            edge=sub(root,'mxCell',id=k,edge=1,parent='1',source=a,target=b,style=style)
            geom=sub(edge,'mxGeometry',relative=1,**{'as':'geometry'})
            if via:
                arr=sub(geom,'Array',**{'as':'points'})
                for x,y in via:sub(arr,'mxPoint',x=x,y=y)
            tracks.extend((k,p,q) for p,q in zip(pts,pts[1:]))
            used.update([a,b]);a=b;via=[]
    require(used==set(nodes),'Isolated nodes '+str(set(nodes)-used))
    def hits(p,q,rect):
        lo,hi=0,1
        for a,b,c,r in zip(p,q,rect[:2],rect[2:]):
            if a==b:
                if abs(a-c)>r:return False
            else:
                t1,t2=sorted(((c-r-a)/(b-a),(c+r-a)/(b-a)))
                lo,hi=max(lo,t1),min(hi,t2)
        return lo<=hi
    rects=[]
    def overlap(x,y,w,h):return any(abs(x-u)<w+i and abs(y-v)<h+j for u,v,i,j in rects)
    for k,n in nodes.items():
        x,y=pos(k)
        require(not overlap(x,y,24,24),'Overlapping unit '+k)
        rects.append((x,y,23,23))
        for ray,p,q in tracks:
            if k not in (edges[ray]['source'],edges[ray]['target']) and hits(p,q,rects[-1]):warnings.append(ray+' crosses '+k)
        g=sub(svg,'g',id=k)
        for pts in symbols.glyph(n['symbol']):line(g,[(x+i-20,y+j-20) for i,j in pts],INK)
        box(k,x,y,44,44,'shape='+symbols.stencil(n['symbol'])+';strokeColor='+INK+';strokeWidth=2;fillColor=none;')
    for k,n in nodes.items():
        x,y=pos(k);s=n['label'];w=length(s,label_size)/2+5
        lines=n['details']
        w=max([w]+[length(t,detail_size)/2+6 for t in lines])
        h=4+label_size/2+leading*len(lines)/2
        positions={'B':(x,y+26+h),'T':(x,y-26-h),'L':(x-27-w,y),'R':(x+27+w,y)}
        options=[positions[side] for side in dict.fromkeys(n['side']+'BTLR')]
        options.extend((x+sx*(w+22),y+sy*(h+24)) for sx in [1,-1] for sy in [-1,1])
        if lines:
            options.extend((x+sx*(w+5),y+sy*(h+26)) for sx in [1,-1] for sy in [1,-1])
        for a,b in options:
            if a-w>0 and a+w<W and 42<b-h and b+h<H-45 and not overlap(a,b,w,h) and not any(hits(p,q,(a,b,w,h)) for _,p,q in tracks):break
        else:
            a,b=positions['B'];warnings.append('Review label '+k)
        rects.append((a,b,w,h))
        b-=leading*len(lines)/2
        text(k+'-label',a,b,s,label_size,k,x-22,y-22)
        for j,t in enumerate(lines,1):text(k+'-line'+str(j),a,b+leading*j,t,detail_size,k,x-22,y-22)
        n['label_id']=k+'-label'
    labels={}
    for idx,(px,py,s,region) in enumerate(tags):
        a,b=X+px*144,Y+py*110
        size=round(17*type_scale) if s.startswith('§ ') else detail_size
        half=max(10,size/2+3)
        w=length(s,size)/2+4
        require(48<b<H-50,'Tag outside drawing '+s)
        requested=(a,b)
        for dx,dy in [(0,0)]+[(x*r,y*r) for r in (4,8,12,16,20,24) for x,y in ((0,1),(0,-1),(1,0),(-1,0))]:
            u,v=a+dx,b+dy
            if u-w<=0 or u+w>=W or not 48<v<H-50:continue
            if not overlap(u,v,w,half) and not any(hits(p,q,(u,v,w,half)) for _,p,q in tracks):
                a,b=u,v
                break
        else:warnings.append('Label conflict '+s)
        rects.append((a,b,w,half))
        key='tag-'+str(idx+1)
        text(key,a,b,s,size)
        labels[key]=dict(x=a,y=b,label=s,region=region,requested=requested)
        if bindings and key in bindings:
            edge=bindings[key]
            path=edges[edge]['points']
            length_sum=sum(math.dist(u,v) for u,v in zip(path,path[1:]))
            first=math.dist(path[0],path[1])
            px,py=[(u+v)/2 for u,v in zip(path[0],path[1])]
            labels[key]['edge']=edge
            anchors[key]['parent']=edge
            cell=root.find("mxCell[@id='"+key+"']")
            cell.set('parent',edge)
            cell.set('connectable','0')
            cell.set('style','edgeLabel;resizable=0;'+cell.get('style').removeprefix('text;'))
            geometry=cell.find('mxGeometry')
            geometry.attrib.clear()
            geometry.attrib.update(attr(relative=1,x=first/length_sum-1,y=0,**{'as':'geometry'}))
            sub(geometry,'mxPoint',x=a-px,y=b-py,**{'as':'offset'})
    kinds=list(dict.fromkeys(e['kind'] for e in edges.values()))
    for i,kind in enumerate(kinds):
        x=(i+.5)*W/len(kinds)
        text('legend-'+kind,x,H-24,kind,detail_size)
        line(sub(svg,'g',id='key-'+kind),[(x-25,H-39),(x+25,H-39)],palette[kind],3,kind in ('data','control'))
        box('key-'+kind,x,H-39,50,3,'shape=line;strokeWidth=3;strokeColor='+palette[kind]+';dashed='+str(int(kind in ('data','control')))+';')
    require(W*H<12000000,'Page too large')
    out.mkdir(parents=True,exist_ok=False)
    for ext,tree in [('svg',svg),('drawio',mx)]:
        f=out/('figure.'+ext)
        ET.ElementTree(tree).write(f,encoding='utf-8',xml_declaration=True)
        ids=[a.get('id') for a in ET.parse(f).iter() if a.get('id')]
        require(len(ids)==len(set(ids)),'Duplicate ID')
    doc.subset_fonts()
    doc.save(out/'figure.pdf',deflate=True,garbage=4)
    doc.close()
    with pdf.open(out/'figure.pdf') as saved:
        pix=saved[0].get_pixmap(matrix=pdf.Matrix(2,2))
        render_hash=hashlib.sha256(pix.samples_mv).hexdigest()
        pix.set_dpi(144,144)
        pix.save(out/'figure.png')
    evidence=dict(source=source.name,sha256=hashlib.sha256(source.read_bytes()).hexdigest(),title=title,
                  render_sha256=render_hash,plan_sha256=hashlib.sha256(plan.read_bytes()).hexdigest(),
                  size=[W,H],anchors=anchors,nodes=nodes,edges=edges,tags=labels,crossings=crossings,notes=notes,warnings=warnings,layout='Schematic. Positions and offsets illustrative. Only named endpoints connect.')
    (out/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    from check_optics import check
    review=check(out,source,plan)
    print(len(nodes),'nodes',len(edges),'edges',review)
    return review
if __name__=='__main__':render(*sys.argv[1:])
