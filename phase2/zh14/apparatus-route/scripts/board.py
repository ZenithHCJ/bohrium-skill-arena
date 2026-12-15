"""Column plans for exploded assemblies, instrument chains and decision maps."""
from pathlib import Path
import sys,re,math,json,hashlib,base64,zlib,html
from urllib.parse import quote
import xml.etree.ElementTree as ET
import pymupdf as pdf
from native import embed,inspect
from optics import require,sub,attr
from quick import read,dump
import shutil
from passages import verify
INK='#142D41'
PALETTE=['#146090','#08736C','#824A97','#A54921']
LIGHT=['#ECF5FB','#E8F7F3','#F4EEF8','#FFF1E8']
FORMS='plate frame cross mesh base gap pair shell port rack opposed jacket tiltL tiltR'.split()
def part(kind):
    return kind in FORMS or re.fullmatch('strips(?:[1-9]|[1-5][0-9]|6[0-4])|bays[1-4]x[1-4]',kind)
TYPES=FORMS+'step dataset gate end note exit table'.split()

def sections(raw):
    items=[];ref=''
    for t in map(str.strip,raw.splitlines()):
        if t.startswith('@ '):ref=t[2:]
        if not t.startswith('= '):continue
        kind,_,tail=t[2:].partition(' ')
        fields=[s.strip() for s in tail.split('|')]
        require(ref and all(fields) and len(fields)=={'housing':4,'axial':7}.get(kind),'Check inset fields or source')
        require(kind not in [a for a,b,c in items],'Duplicate inset')
        items.append((kind,fields,ref))
    return items

def parse(raw):
    cols=[];nodes={};edges=[];notes=[];changes=[];title='';region='';prev=None
    def connect(a,b,label):
        require(region and a!=b,'Check evidence and endpoints')
        edges.append(dict(id='link-'+str(len(edges)+1),source=a,target=b,kind=label or 'next',region=region))
    for line in map(str.strip,raw.splitlines()):
        if not line or line.startswith(('//','= ')):continue
        key,_,tail=line.partition(' ')
        if key=='!':title=tail
        elif key=='@':region=tail
        elif key=='#':
            cols.append(tail);row=0;prev=None
        elif key=='.':
            skip=int(tail or '1')
            require(skip>0,'Use positive row skip')
            row+=skip
        elif key=='?':notes.append(tail)
        elif key=='~':changes.append(tail)
        elif key=='>':
            a,b,*label=tail.split(maxsplit=2)
            connect(a,b,label[0] if label else '')
        else:
            require(cols and region,'Define column and source first')
            auto=key.startswith(('+','-'))
            k,_,relation=key.lstrip('+-').partition(':')
            require(not relation or auto,'Label an incoming connection with +id:label')
            require(re.fullmatch('[a-zA-Z][a-zA-Z0-9_]*',k) and k not in nodes,'Duplicate or invalid '+k)
            typ,_,content=tail.partition(' ')
            if typ not in TYPES and not part(typ):typ,content='step',tail
            fields=[t.strip() for t in content.split('|')]
            require(all(fields),'Empty text '+k)
            nodes[k]=dict(id=k,label=fields[0],details=fields[1:],symbol=typ,col=len(cols)-1,row=row,region=region)
            if auto:
                require(prev,'First item may not start with +')
                origin,target=(k,prev) if key.startswith('-') else (prev,k)
                connect(origin,target,relation or ('stack' if part(typ) and part(nodes[prev]['symbol']) else ''))
            prev=k;row+=1
    require(title and 1<=len(cols)<=5 and nodes and edges,'Supply title, columns, content and links')
    seen=set()
    for e in edges:
        a,b=e['source'],e['target']
        require(a in nodes and b in nodes and (a,b) not in seen,'Missing or repeated '+a+' to '+b)
        seen.add((a,b))
    for k,n in nodes.items():
        if n['symbol']=='gate':
            labels=[e['kind'] for e in edges if e['source']==k]
            require(len(set(labels))>=2 and 'next' not in labels,'Gate needs distinct labeled exits '+k+' (use step for unknown alternatives)')
    return title,cols,nodes,edges,notes,changes

def marks(kind):
    # Local coordinates, panel width 132 and height 64. No raster resources.
    top=[(3,40),(32,9),(129,9),(100,40),(3,40)]
    face=[(3,40),(3,49),(100,49),(129,18),(129,9)]
    def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
    if kind=='rack':
        return [rect(4,2,124,60),rect(10,7,112,50),rect(16,29,100,24),[(10,25),(122,25)]]+[rect(x,11,17,10) for x in range(17,110,23)]
    if kind=='opposed':
        p=[rect(3,49,126,4),rect(64,14,4,35),rect(65,26,2,10)]
        for sign in (1,-1):
            for trace in [rect(37,16,22,30),[(37,16),(26,22),(8,22),(8,40),(26,40),(37,46)],rect(4,14,4,35),[(38,18),(57,37)],[(37,27),(55,45)],[(44,17),(58,31)],[(37,35),(47,45)]]:
                p.append([(66+sign*(x-66),y) for x,y in trace])
        return p
    if kind=='jacket':
        return [rect(6,3,120,58),rect(14,11,104,42)]+[[(x,y),(x+6,y+6)] for x in range(7,118,8) for y in (4,54)]
    if kind.startswith('bays'):
        cols,rows=map(int,kind[4:].split('x'))
        w,h=116/cols,50/rows
        return [rect(3,3,126,58)]+[rect(10+i*w,9+j*h,w-4,h-4) for i in range(cols) for j in range(rows)]
    if kind=='pair':
        return [[(3,19),(59,19),(59,45),(3,45),(3,19)],[(73,19),(129,19),(129,45),(73,45),(73,19)],[(66,7),(66,57)],[(38,19),(38,45)],[(94,19),(94,45)]]
    if kind=='shell':
        return [[(3,5),(129,5),(129,59),(3,59),(3,5)],[(13,14),(119,14),(119,50),(13,50),(13,14)],[(27,22),(105,22),(105,42),(27,42),(27,22)]]
    if kind=='gap':return [[(3,y),(129,y)] for y in (10,54)]+[[(66,14),(66,50)],[(61,19),(66,14),(71,19)],[(61,45),(66,50),(71,45)]]
    paths=[top,face,[(100,40),(100,49)]]
    if kind in ('tiltL','tiltR'):
        shift=-9 if kind=='tiltL' else 9
        paths.extend([[(x,24),(x+shift,38)] for x in range(29,95,7)])
    if kind.startswith('strips'):
        count=int(kind[6:])
        paths.extend([[(9+88*(i+.5)/count,37),(32+88*(i+.5)/count,12)] for i in range(count)])
    if kind in ('frame','cross','base'):
        paths.append([(21,35),(41,14),(112,14),(92,35),(21,35)])
    if kind=='cross':paths.extend([[(21,35),(112,14)],[(41,14),(92,35)]])
    if kind=='mesh':
        paths.extend([[(x,37),(x+23,12)] for x in range(11,97,9)])
        paths.extend([[(32-i,9+i),(128-i,9+i)] for i in [6,12,18,24]])
    if kind=='base':paths.extend([[(3,49),(3,59),(100,59),(129,28),(129,18)],[(100,49),(100,59)]])
    if kind=='port':
        for x in (41,89):paths.append([(x+9*math.cos(i*math.pi/12),24+5*math.sin(i*math.pi/12)) for i in range(25)])
    return paths

def stencil(kind):
    shape=ET.Element('shape',name=kind,w='132',h='64',aspect='fixed',strokewidth='inherit')
    fg=sub(shape,'foreground')
    for line in marks(kind):
        path=sub(fg,'path')
        for i,(x,y) in enumerate(line):sub(path,'move' if i==0 else 'line',x=x,y=y)
        sub(fg,'stroke')
    enc=quote(ET.tostring(shape,encoding='unicode'),safe='').encode()
    z=zlib.compressobj(9,zlib.DEFLATED,-15)
    return 'stencil('+base64.b64encode(z.compress(enc)+z.flush()).decode()+')'

def draw(j,src,job):
    raw=(j/'board.txt').read_text('utf-8-sig')
    title,cols,nodes,edges,notes,changes=parse(raw)
    diagrams=sections(raw)
    shift=285 if diagrams else 0
    with pdf.open(src) as doc:
        for obj in list(nodes.values())+edges+[dict(id=k,region=ref) for k,fields,ref in diagrams]:
            refs=re.findall(r'(?i)\bp(?:age|p)?[. ]*([0-9]+)(?:[-–]([0-9]+))?',obj['region'])
            require(refs and all(1<=int(a)<=int(b or a)<=len(doc) for a,b in refs),'Check PDF reference '+obj['id'])
    CW=450;G=116;M=32
    W=M*2+len(cols)*CW+(len(cols)-1)*G
    widths={}
    def width(t,size,bold=False):
        face='hebo' if bold else 'helv'
        if any(ord(c)>255 for c in t):face='cjk'
        if face not in widths:widths[face]=pdf.Font(face)
        return widths[face].text_length(t,fontsize=size)
    def wrap(t,cap,size,bold):
        parts=[]
        while width(t,size,bold)>cap:
            i=1
            while i<len(t) and width(t[:i+1],size,bold)<=cap:i+=1
            cut=t.rfind(' ',0,i+1)
            if cut<i*.45:cut=i
            parts.append(t[:cut]);t=t[cut:].strip()
        return parts+[t] if t else parts
    rows=max(n['row'] for n in nodes.values())+1
    require(rows<=25,'Split long maps into columns')
    heights=[80]*rows
    content={}
    for k,n in nodes.items():
        cap=CW-(178 if part(n['symbol']) else 78 if n['symbol'] in ('gate','exit','end') else 36)
        lines=[(a,19,True) for a in wrap(n['label'],cap,19,True)]
        if n['symbol']=='table':
            data=[v.split('/') for v in n['details']]
            require(data and 2<=len(data[0])<=6 and all(len(v)==len(data[0]) for v in data),'Check table columns '+k)
            lines.extend((v,16,False) for v in data)
        else:
            for detail in n['details']:lines.extend((a,16,False) for a in wrap(detail,cap,16,False))
        content[k]=lines
        heights[n['row']]=max(heights[n['row']],26+22*len(lines))
    yy=[135+shift]
    for h in heights:yy.append(yy[-1]+h+47)
    H=yy[-1]+42
    require(W*H<11500000,'Split oversized page')
    svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox=f'0 0 {W} {H}',width=str(W),height=str(H))
    mx=ET.Element('mxfile')
    root=sub(sub(sub(mx,'diagram',name=title),'mxGraphModel',pageWidth=W,pageHeight=H),'root')
    sub(root,'mxCell',id='0');sub(root,'mxCell',id='1',parent='0')
    doc=pdf.open();page=doc.new_page(width=W,height=H)
    def rgb(c):return tuple(v/255 for v in bytes.fromhex(c[1:]))
    def box(k,x,y,w,h,style,value='',parent='1'):
        el=sub(root,'mxCell',id=k,vertex=1,parent=parent,style=style,value=html.escape(value) if 'html=1' in style else value)
        sub(el,'mxGeometry',x=x,y=y,width=w,height=h,**{'as':'geometry'})
        return el
    def rect(g,x,y,w,h,c):
        sub(g,'rect',x=x,y=y,width=w,height=h,fill=c)
        page.draw_rect((x,y,x+w,y+h),color=None,fill=rgb(c))
    def line(g,pts,c,fill=False):
        sub(g,'polygon' if fill else 'polyline',points=' '.join(f'{x},{y}' for x,y in pts),stroke=c,fill=c if fill else 'none',**{'stroke-width':2})
        page.draw_polyline(pts,color=rgb(c),width=2,fill=rgb(c) if fill else None,closePath=fill)
    def text(k,g,x,y,t,size=16,bold=False,c=INK,parent='1',dx=0,dy=0,cap=CW-10):
        key,face=embed(page,t,bold)
        while face.text_length(t,fontsize=size)>cap and size>13:size-=1
        w=face.text_length(t,fontsize=size)
        require(w<=cap and x+w<W and x>=0,'Shorten '+k)
        sub(g,'text',id=k,x=x,y=y+size*.34,fill=c,**{'font-family':'Arial, sans-serif','font-size':size,'font-weight':700 if bold else 400}).text=t
        page.insert_text((x,y+size*.34),t,fontname=key,fontsize=size,color=rgb(c))
        if parent is not None:box(k,x-dx,y-dy-size*.75,w+6,size*1.5,f'text;align=left;verticalAlign=middle;spacing=0;strokeColor=none;fillColor=none;fontColor={c};fontSize={size};fontStyle={int(bold)};',t,parent)
    text('board-title',svg,M,38,title,26,True,cap=W-2*M)
    if diagrams:
        from section import panels
        panels(diagrams,W,svg,rect,box,text,line,sub,require)
    for idx,name in enumerate(cols):
        x=M+idx*(CW+G);c=PALETTE[idx%4]
        rect(svg,x,78+shift,CW,39,c)
        box('band-'+str(idx),x,78+shift,CW,39,'strokeColor=none;fillColor='+c+';')
        text('heading-'+str(idx),svg,x+14,97+shift,str(idx+1).zfill(2)+'   '+name,19,True,'#FFFFFF',cap=CW-22)
    for k,n in nodes.items():
        col,row,kind=n['col'],n['row'],n['symbol']
        x=M+col*(CW+G);y=yy[row];h=heights[row]
        n['bounds']=[x,y,CW,h]
        idx={'gate':3,'end':1,'note':2}.get(kind,col%4)
        c,bg=PALETTE[idx],LIGHT[idx]
        if kind=='note':c,bg='#425367','#F2F4F6'
        if kind=='exit':c,bg='#96352B','#FDEDE9'
        if kind=='table':c,bg='#284766','#E6EFF7'
        g=sub(svg,'g',id=k)
        rect(g,x,y,CW,h,bg);rect(g,x,y,5,h,c)
        box(k,x,y,CW,h,'rounded=0;strokeColor=none;fillColor='+bg+';')
        box(k+'-bar',0,0,5,h,'strokeColor=none;fillColor='+c+';',parent=k)
        tx=x+17
        if kind in ('gate','exit','end'):
            cx,cy=x+30,y+h/2
            if kind=='gate':
                line(g,[(cx-14,cy),(cx,cy-14),(cx+14,cy),(cx,cy+14),(cx-14,cy)],c,True)
                box(k+'-symbol',16,h/2-14,28,28,'rhombus;fillColor='+c+';strokeColor='+c+';',parent=k)
            else:
                rect(g,cx-9,cy-9,18,18,c)
                box(k+'-symbol',21,h/2-9,18,18,'fillColor='+c+';strokeColor=none;',parent=k)
            tx=x+57
        if part(kind):
            sx=x+13;sy=y+h/2-32
            for pts in marks(kind):line(g,[(sx+u,sy+v) for u,v in pts],c)
            box(k+'-part',13,h/2-32,132,64,'shape='+stencil(kind)+';strokeWidth=2;strokeColor='+c+';fillColor=none;',parent=k)
            tx=x+160
        for m,(label,size,bold) in enumerate(content[k]):
            if isinstance(label,list):
                yy0=y+h/2+22*(m-(len(content[k])-1)/2)
                stride=(CW-34)/len(label)
                for idx,cell in enumerate(label):
                    text(k+'-t'+str(m)+'-'+str(idx),g,tx+idx*stride,yy0,cell.strip(),16,idx==0,c if idx==0 else INK,k,x,y,stride-4)
                continue
            text(k+'-t'+str(m),g,tx,y+h/2+22*(m-(len(content[k])-1)/2),label,size,bold,c if bold else INK,k,x,y,CW-(tx-x)-8)
    warnings=[]
    # Keep same-row links straight, fan additional paths toward their destination.
    slots={}
    from collections import defaultdict
    groups=defaultdict(list)
    for edge in edges:
        a,b=edge['source'],edge['target']
        for here,there in [(a,b),(b,a)]:
            n,m=nodes[here],nodes[there]
            if n['col']==m['col']:continue
            groups[here,1 if m['col']>n['col'] else -1].append((m['row']-n['row'],edge['id']))
    for (k,side),items in groups.items():
        for i,(delta,key) in enumerate(sorted(items)):
            slots[k,key]=.5 if len(items)==1 else .18+.64*i/(len(items)-1)
    used=set()
    for e in edges:
        a,b=e['source'],e['target']
        left,right=nodes[a],nodes[b]
        x,y,w,h=left['bounds'];u,v,_,hh=right['bounds']
        label=e['kind'];shown='' if label in ('next','stack') else label
        c='#415974'
        if label.lower() in ('no','fail','reject','stop'):c='#AD4324'
        if label.lower() in ('yes','pass','accept'):c='#06715B'
        if u==x:
            down=v>y
            ax=bx=79 if label=='stack' else CW/2
            first=(x+ax,y+h if down else y);last=(u+bx,v if down else v+hh)
            if abs(left['row']-right['row'])==1:pts=[first,last]
            else:
                side=-1 if left['col']==0 else 1
                xx=x if side==-1 else x+w
                mid=xx+side*21
                pts=[(xx,y+h/2),(mid,y+h/2),(mid,v+hh/2),(xx,v+hh/2)]
        else:
            sign=1 if u>x else -1
            af,bf=slots[a,e['id']],slots[b,e['id']]
            if left['row']==right['row']:
                af=bf=.5
            first=(x+w if sign==1 else x,y+h*af)
            last=(u if sign==1 else u+w,v+hh*bf)
            mid=(first[0]+last[0])/2
            pts=[first,last] if first[1]==last[1] else [first,(mid,first[1]),(mid,last[1]),last]
            if abs(left['col']-right['col'])>1:warnings.append('Check nonadjacent columns '+a+' '+b)
        for point in (pts[0],pts[-1]):
            if point in used:warnings.append('Shared port '+a+' '+b)
            used.add(point)
        e['points']=pts
        g=sub(svg,'g',id=e['id']);line(g,pts,c)
        (r,t),(z,q)=pts[-2:];dist=math.hypot(z-r,q-t)
        dx,dy=(z-r)/dist,(q-t)/dist
        line(g,[(z,q),(z-10*dx+4*dy,q-10*dy-4*dx),(z-10*dx-4*dy,q-10*dy+4*dx)],c,True)
        style=f'edgeStyle=none;strokeColor={c};strokeWidth=2;endArrow=block;endFill=1;'
        for prefix,pt,xx,yy0,ht in [('exit',pts[0],x,y,h),('entry',pts[-1],u,v,hh)]:
            style+=f'{prefix}X={(pt[0]-xx)/CW};{prefix}Y={(pt[1]-yy0)/ht};{prefix}Perimeter=0;'
        cell=sub(root,'mxCell',id=e['id'],edge=1,parent='1',source=a,target=b,style=style)
        geo=sub(cell,'mxGeometry',relative=1,**{'as':'geometry'})
        if len(pts)>2:
            arr=sub(geo,'Array',**{'as':'points'})
            for xx,yy0 in pts[1:-1]:sub(arr,'mxPoint',x=xx,y=yy0)
        if shown:
            segs=[math.dist(i,l) for i,l in zip(pts,pts[1:])]
            idx=segs.index(max(segs))
            p1,p2=pts[idx:idx+2]
            xx=(p1[0]+p2[0])/2;yy0=(p1[1]+p2[1])/2
            offx,offy=(12,0) if p1[0]==p2[0] else (-width(shown,15,True)/2,-14)
            if u!=x and p1[0]==p2[0] and width(shown,15,True)>43:
                offx=-width(shown,15,True)/2
                offy=0
                rect(g,xx+offx-3,yy0-11,width(shown,15,True)+6,22,'#FFFFFF')
            text(e['id']+'-tag',g,xx+offx,yy0+offy,shown,15,True,c,None,cap=105)
            tag=sub(root,'mxCell',id=e['id']+'-tag',parent=e['id'],vertex=1,value=shown,style=f'edgeLabel;align=left;verticalAlign=middle;fontStyle=1;fontSize=15;fontColor={c};labelBackgroundColor=#FFFFFF;')
            g2=sub(tag,'mxGeometry',relative=1,x=(2*sum(segs[:idx])+segs[idx])/sum(segs)-1,y=0,**{'as':'geometry'})
            sub(g2,'mxPoint',x=offx,y=offy,**{'as':'offset'})
    refs_sorted=sorted({int(z) for item in list(nodes.values())+edges for z in re.findall(r'(?i)\bp(?:age|p)?[. ]*([0-9]+)',item['region'])})
    legend='Schematic  /  Arrow: order or transfer     •     PDF pp. '+', '.join(map(str,refs_sorted))
    text('board-key',svg,M,H-32,legend,15,False,cap=W-2*M)
    out=j/'board-work'
    seq=1
    while out.exists():
        seq+=1
        out=j/f'board-work-{seq}'
    out.mkdir()
    (out/'board.txt').write_text(raw,'utf8')
    for ext,tree in [('svg',svg),('drawio',mx)]:ET.ElementTree(tree).write(out/('figure.'+ext),encoding='utf-8',xml_declaration=True)
    doc.save(out/'figure.pdf',garbage=4,deflate=True);doc.close()
    with pdf.open(out/'figure.pdf') as doc:
        doc[0].get_pixmap(matrix=pdf.Matrix(2,2)).save(out/'figure.png')
        z=min(1.3,1600/W)
        doc[0].get_pixmap(matrix=pdf.Matrix(z,z)).save(out/'view.png')
    stats=inspect(out)
    case=read(job)
    r=dict(case_id=case['case_id'],status='partial',nodes=list(nodes.values()),edges=edges,limitations=notes+warnings,
           sources=[dict(file=src.name,sha256=hashlib.sha256(src.read_bytes()).hexdigest())],change_log=changes or ['Reconstructed from cited material'],checks=[str(stats),'Embedded fonts and PDF/PNG equivalence checked'],artifacts=['figure.'+z for z in ['svg','drawio','pdf','png']])
    refs=j/'quotes.txt'
    if diagrams:r['sources'][0]['sections']=[dict(id='inset-'+str(i),kind=k,labels=fields,region=ref) for i,(k,fields,ref) in enumerate(diagrams)]
    if (j/'branches.json').is_file():
        inspect(out,2,j/'branches.json')
        r['checks'].append('Verified direct targets against independent branch list')
    if refs.is_file():
        r['sources'][0].update(verify(src,refs.read_text('utf-8-sig').splitlines()))
        r['checks'].append('Verified selected passages on physical PDF pages')
    dump(out/'result.json',r)
    from check_board import check
    check(out,src)
    dump(out/'state.json',dict(warnings=warnings,hashes=hashes(j,job,src,out,r)))
    print('Inspect',out/'view.png',warnings)

def hashes(j,job,src,out,r):
    files=[j/'board.txt',job,src,out/'board.txt',out/'result.json',*[out/z for z in r['artifacts']]]
    if (j/'quotes.txt').is_file():files.append(j/'quotes.txt')
    if (j/'branches.json').is_file():files.append(j/'branches.json')
    return [hashlib.sha256(p.read_bytes()).hexdigest() for p in files]

def deliver(j,src,job,dest):
    out=j/'board-work'
    seq=1
    while (j/f'board-work-{seq+1}').is_dir():
        seq+=1
        out=j/f'board-work-{seq}'
    require((out/'state.json').is_file(),'Latest build incomplete. Fix the reported issue and rebuild.')
    state=read(out/'state.json');r=read(out/'result.json')
    require(not state['warnings'],'Review layout warnings before delivery')
    require(state['hashes']==hashes(j,job,src,out,r),'Rebuild changed inputs')
    keys=read(job)['output_contract']
    if isinstance(keys,dict):keys=keys.get('required',list(keys))
    require(set(keys)<=r.keys(),'Custom contract: adapt draft manually')
    require(not dest.exists() or not any(dest.iterdir()),'Use empty delivery folder')
    dest.mkdir(parents=True,exist_ok=True)
    for name in r['artifacts']:shutil.copyfile(out/name,dest/name)
    r['status']='complete';r['checks'].append('Operator confirmed visual and evidence review')
    dump(dest/'result.json',r)
    print(inspect(dest))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['build','complete'])
    p.add_argument('folder',type=Path)
    for name in ['source','case','dest']:p.add_argument('--'+name,type=Path)
    a=p.parse_args();j=a.folder
    src=a.source or j/'original.pdf';case=a.case or j/'case.json'
    if a.mode=='build':draw(j,src,case)
    else:deliver(j,src,case,a.dest or j/'out')
