"""Source-linked equipment and route figures, one JSON scene per drawing."""
import argparse, hashlib, json, math, re, shutil, time, warnings
import xml.etree.ElementTree as ET
from pathlib import Path
from itertools import pairwise
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
from matplotlib import font_manager as fm

STYLES={'material':('#007566',()),'energy':('#B85018',(6,2)),
        'signal':('#6845A4',(2,2)),'sequence':('#1C4B75',()),
        'return':('#A33755',(7,2,2,2)),'optical':('#097994',()),
        'waste':('#645854',(4,3)),'assembly':('#4D6075',())}
INK='#142F47'
SIDES={'R':(1,0),'L':(-1,0),'B':(0,1),'T':(0,-1)}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def dump(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
def anchor(n,s):
    dx,dy=SIDES[s[0]]
    frac=float(s[1:] or .5)
    need(.1<=frac<=.9,'Port fraction must be 0.1 to 0.9')
    u,v=((dx+1)/2 if dx else frac,(dy+1)/2 if dy else frac)
    return (n['x']+(u-.5)*n['w'],n['y']+(v-.5)*n['h']),(u,v)
def hits(a,b,box):
    x,y,w,h=box
    return (min(a[0],b[0])<x+w/2 and max(a[0],b[0])>x-w/2 and
            min(a[1],b[1])<y+h/2 and max(a[1],b[1])>y-h/2)
def clash(a,b,c,d):
    for i in (0,1):
        j=1-i
        if a[i]==b[i]==c[i]==d[i] and max(min(a[j],b[j]),min(c[j],d[j]))<=min(max(a[j],b[j]),max(c[j],d[j])):
            return True
    return False

def channels(n):
    used=set()
    levels=[]
    for pair in n.get('channels',[]):
        a,b=pair
        ports=n['ports']
        need(a in ports and b in ports and a not in used and b not in used,'Check internal port pairing '+n['id'])
        used.update(pair)
        entry,exit=ports[a],ports[b]
        need(entry['direction']=='in' and exit['direction']=='out' and entry['kind']==exit['kind']=='material','Check channel flow '+n['id'])
        left,right=entry['at'],exit['at']
        need({left[0],right[0]}=={'L','R'},'Use opposite side ports')
        y=anchor(n,left)[0][1]
        need(abs(y-anchor(n,right)[0][1])<.01,'Channels must align')
        need(abs(y-n['y'])>=48 and all(abs(y-v)>=20 for v in levels),'Reserve space for channel arrows')
        levels.append(y)
        yield y,1 if left[0]=='L' else -1


def prepare(scene,archive):
    raw=archive.read_bytes()
    lines=raw.decode('utf-8-sig').splitlines()
    width,height=scene.get('size',[1200,720])
    dpi=scene.get('dpi',144)
    need(420<=width<=5000 and 280<=height<=5000 and 48<=dpi<=1200 and width*height*(dpi/72)**2<=45000000,'Page or DPI outside render budget')
    records=scene['nodes']+scene['edges']
    ids=[n['id'] for n in records]
    need(len(ids)==len(set(ids)) and all(re.fullmatch('[A-Za-z][A-Za-z0-9_]*',k) for k in ids),'Use unique simple IDs')
    refs={}
    for item in records:
        nums=item['ref'] if isinstance(item['ref'],list) else [item['ref']]
        need(nums and all(type(i)==int and 1<=i<=len(lines) and lines[i-1].strip() for i in nums),'Bad source line '+item['id'])
        refs[item['id']]=[dict(line=i,quote=lines[i-1]) for i in nums]
    nodes={n['id']:n for n in scene['nodes']}
    kinds=list(dict.fromkeys(e['kind'] for e in scene['edges']))
    need(nodes and kinds and all(k in STYLES for k in kinds),'Need nodes and known flows')
    cols=max(1,int(width//208))
    bottom=height-42-32*math.ceil(len(kinds)/cols)
    obstacles=[]
    for n in nodes.values():
        n.setdefault('w',190)
        n.setdefault('h',84)
        x,y,w,h=[n[k] for k in ('x','y','w','h')]
        need(n['label'].strip() and w>=65 and h>=46 and 15<=x-w/2<x+w/2<=width-15 and 92<=y-h/2<y+h/2<=bottom,'Out of page or reserved area '+n['id'])
        need(all(abs(x-X)>=(w+W)/2+8 or abs(y-Y)>=(h+H)/2+8 for X,Y,W,H in obstacles),'Overlapping node '+n['id'])
        obstacles.append((x,y,w,h))
    steps=[n['step'] for n in nodes.values() if 'step' in n]
    need(all(type(i)==int and i>0 for i in steps) and len(steps)==len(set(steps)),'Duplicate or invalid step')
    from graphlib import TopologicalSorter
    deps={k:set() for k in nodes}
    used=set()
    for e in scene['edges']:
        a,b=e['src'],e['dst']
        need(a in nodes and b in nodes,'Missing endpoint '+e['id'])
        if e['kind']=='sequence':
            deps[b].add(a)
        for obj,portfield,sidefield in [(nodes[a],'source_port','out'),(nodes[b],'destination_port','in')]:
            if 'ports' not in obj:
                continue
            name=e.get(portfield)
            need(name in obj['ports'],'Undeclared interface '+e['id'])
            port=obj['ports'][name]
            need(port['direction']==sidefield and port['kind']==e['kind'],'Interface conflict '+e['id'])
            need(e.get(sidefield)==port['at'],'Wrong physical port '+e['id'])
            token=(obj['id'],name)
            need(token not in used,'Reused interface '+e['id'])
            used.add(token)
    list(TopologicalSorter(deps).static_order())
    for k,n in nodes.items():
        list(channels(n))
        if 'requires' in n:
            need(set(n['requires'])==deps[k],'Missing or extra prerequisite '+k)
        for name,port in n.get('ports',{}).items():
            need(port.get('optional') or (k,name) in used,'Unconnected interface '+k+' '+name)
    segments=[]
    paths={}
    crossings=[]
    tags=[]
    for e in scene['edges']:
        k=e['id']
        a,b=e['src'],e['dst']
        need(a!=b and a in nodes and b in nodes,'Unresolved endpoint '+k)
        A,B=nodes[a],nodes[b]
        if e['kind']=='sequence' and 'step' in A and 'step' in B:
            need(A['step']<B['step'],'Reverse sequence '+k)
        if e['kind']=='return':need(e.get('tag','').strip(),'Label the return condition or stream')
        dx,dy=B['x']-A['x'],B['y']-A['y']
        side=('R' if dx>0 else 'L') if abs(dx)>=abs(dy) else ('B' if dy>0 else 'T')
        s=e.get('out',side)
        t=e.get('in',dict(R='L',L='R',B='T',T='B')[side])
        p,uv=anchor(A,s)
        q,st=anchor(B,t)
        x,y=p
        u,v=q
        guesses=[[],[(x,v)],[(u,y)], [((x+u)/2,y),((x+u)/2,v)],[(x,(y+v)/2),(u,(y+v)/2)]]
        for gap in (26,52,80,110,145,190,230,300):
            for sign in (1,-1):
                guesses.extend([[(x+gap*sign,y),(x+gap*sign,v)],[(x,y+gap*sign),(u,y+gap*sign)]])
        # Nearly aligned terminals can need a wider dogleg to preserve arrow clearance.
        if s[0] in 'LR' and t[0] in 'LR' and 0<abs(y-v)<12:
            i=x+26*SIDES[s[0]][0]
            j=u+26*SIDES[t[0]][0]
            for lane in (min(y,v)-26,max(y,v)+26):
                guesses.append([(i,y),(i,lane),(j,lane),(j,v)])
        if s[0] in 'TB' and t[0] in 'TB' and 0<abs(x-u)<12:
            i=y+26*SIDES[s[0]][1]
            j=v+26*SIDES[t[0]][1]
            for lane in (min(x,u)-26,max(x,u)+26):
                guesses.append([(x,i),(lane,i),(lane,j),(u,j)])
        if 'via' in e: guesses=[e['via']]
        for bends in guesses:
            route=[p,*map(tuple,bends),q]
            parts=list(pairwise(route))
            if not all(8<=X<=width-8 and 82<=Y<=bottom+8 for X,Y in route):continue
            if any((X==U)==(Y==V) or math.dist((X,Y),(U,V))<12 for (X,Y),(U,V) in parts):continue
            if any(hits(i,j,box) for i,j in parts for box in obstacles):continue
            if any(clash(i,j,r,l) for i,j in parts for r,l,_ in segments):continue
            if any(clash(i,j,r,l) for ix,(i,j) in enumerate(parts) for r,l in parts[ix+1:]):continue
            def leaves(P,Q,port):
                return sum((w-z)*d for w,z,d in zip(Q,P,SIDES[port[0]]))>0
            if not leaves(p,route[1],s) or not leaves(q,route[-2],t):continue
            bad=False
            for i,j in parts:
                for r,l,other in segments:
                    if (i[0]==j[0])==(r[0]==l[0]):continue
                    hit=(i[0],r[1]) if i[0]==j[0] else (r[0],i[1])
                    if all(math.dist(P,hit)+math.dist(Q,hit)<=math.dist(P,Q)+.001 for P,Q in [(i,j),(r,l)]):
                        if min(math.dist(hit,z) for z in [i,j,r,l])<18 or any(math.dist(hit,c['at'])<18 for c in crossings):bad=True
            if not bad:break
        else: raise ValueError('No clear route for '+k+'; move nodes or specify ports/via')
        for i,j in parts:
            for r,l,other in segments:
                if i[0]==j[0] and r[1]==l[1]:
                    hit=(i[0],r[1])
                elif i[1]==j[1] and r[0]==l[0]:
                    hit=(r[0],i[1])
                else:
                    continue
                if not all(math.dist(P,hit)+math.dist(Q,hit)<=math.dist(P,Q)+.001 for P,Q in [(i,j),(r,l)]):
                    continue
                need(min(math.dist(hit,z) for z in [i,j,r,l])>=18,'Crossing touches port or bend '+k)
                need(all(math.dist(hit,c['at'])>=18 for c in crossings),'Crowded crossing '+k)
                crossings.append(dict(over=k,under=other,at=hit,vertical=i[0]==j[0]))
        segments.extend((i,j,k) for i,j in parts)
        paths[k]=dict(points=route,exit=uv,entry=st)
        if e.get('tag'):
            i,j=max(parts,key=lambda z: math.dist(*z))
            tx,ty=e.get('at',[(i[0]+j[0])/2,(i[1]+j[1])/2-14] if i[1]==j[1] else [i[0]+48,(i[1]+j[1])/2])
            tags.append((k,e['tag'],tx,ty))
    return dict(case_id=scene['case_id'],source_file=archive.name,nodes=scene['nodes'],edges=scene['edges'],
                size=(width,height),dpi=dpi,paths=paths,refs=refs,source_hash=digest(archive),crossings=crossings,
                bottom=bottom,kinds=kinds,cols=cols,tags=tags)

def render(scene,archive,out):
    start=time.perf_counter()
    plan=prepare(scene,archive)
    W,H=plan['size']
    font=scene.get('font','DejaVu Sans')
    fm.findfont(fm.FontProperties(family=font),fallback_to_default=False)
    need(not out.exists(),'Use a fresh directory')
    out.mkdir(parents=True)
    dump(out/'scene.json',scene)
    dump(out/'evidence.json',plan)
    root=ET.Element('mxfile')
    graph=ET.SubElement(ET.SubElement(root,'diagram',name='Route'),'mxGraphModel',pageWidth=str(W),pageHeight=str(H))
    cells=ET.SubElement(graph,'root')
    def cell(key,**opts):
        return ET.SubElement(cells,'mxCell',id=key,**opts)
    cell('0')
    for name in ['Units','Links','Notes']:
        cell('layer-'+name,parent='0',value=name)
    def box(key,x,y,w,h,label,style,layer='Notes'):
        c=cell(key,parent='layer-'+layer,vertex='1',value=label,style=style)
        ET.SubElement(c,'mxGeometry',x=str(x-w/2),y=str(y-h/2),width=str(w),height=str(h),**{'as':'geometry'})
    plt.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'route','pdf.fonttype':42,'font.family':font,'text.parse_math':False})
    warnings.filterwarnings('error',message='Glyph .* missing.*')
    fig=plt.figure(figsize=(W/72,H/72),dpi=72)
    ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
    ax.axis('off')
    typeface=f'fontFamily={font};html=0;whiteSpace=wrap;spacing=0;'
    def text(key,x,y,val,fs,space,height,color=INK,bold=False,left=False,draw=True):
        item=ax.text(x,y,val,fontsize=fs,ha='left' if left else 'center',va='center',color=color,
                     weight='bold' if bold else 'normal',gid=key,zorder=6)
        bounds=item.get_window_extent(fig.canvas.get_renderer())
        need(bounds.width<=space and bounds.height<=height,'Text exceeds box '+key+' '+val)
        if draw:
            box(key,x+space/2 if left else x,y,space,height,val,'text;strokeColor=none;fillColor=none;'+typeface+
                f'fontSize={fs};fontColor={color};fontStyle={int(bold)};align='+('left' if left else 'center')+';')
        return bounds.width
    text('head-title',24,29,scene['title'],22,W-48,36,bold=True,left=True)
    if scene.get('subtitle'):text('head-sub',25,62,scene['subtitle'],13,W-50,22,'#475F75',left=True)
    def connector(key,points,kind,edge=None):
        color,dash=STYLES[kind]
        x,y=points[-1]
        u,v=points[-2]
        dx,dy=(x>u)-(x<u),(y>v)-(y<v)
        arrow=kind!='assembly'
        end=(x-7*dx,y-7*dy) if arrow else (x,y)
        level=3+list(plan['paths']).index(key)/(1+len(plan['paths'])) if edge else 3
        for index,jump in enumerate(plan['crossings']):
            if jump['over']==key:
                cx,cy=jump['at']
                ax.add_patch(plt.Circle((cx,cy),6.5,fc='white',ec='none',gid='gap-'+str(index),zorder=level-.000001))
        ax.plot(*zip(*points[:-1],end),lw=2.25,color=color,gid=key,ls=(0,dash) if dash else '-',zorder=level)
        if arrow:
            ax.add_patch(Polygon([(x,y),(x-11*dx-5*dy,y-11*dy+5*dx),(x-11*dx+5*dy,y-11*dy-5*dx)],fc=color,gid=key+'-tip',zorder=4))
        style=f'edgeStyle=none;rounded=0;strokeWidth=2.25;strokeColor={color};endArrow='+('block' if arrow else 'none')+';endSize=9;dashed='+str(int(bool(dash)))+';'
        if dash:style+='dashPattern='+' '.join(map(str,dash))+';'
        if edge:
            if any(j['over']==key for j in plan['crossings']):style+='jumpStyle=gap;jumpSize=13;'
            planedge=plan['paths'][key]
            a,b=edge['src'],edge['dst']
            for name,port in [('exit',planedge['exit']),('entry',planedge['entry'])]:
                style+=f'{name}X={port[0]};{name}Y={port[1]};{name}Perimeter=0;'
        else:
            a,b=key+'-a',key+'-b'
            for name,pt in [(a,points[0]),(b,points[-1])]:
                box(name,*pt,1,1,'','opacity=0;')
        c=cell(key,parent='layer-Links' if edge else 'layer-Notes',edge='1',source=a,target=b,style=style)
        geom=ET.SubElement(c,'mxGeometry',relative='1',**{'as':'geometry'})
        if len(points)>2:
            arr=ET.SubElement(geom,'Array',**{'as':'points'})
            for X,Y in points[1:-1]:ET.SubElement(arr,'mxPoint',x=str(X),y=str(Y))
    for n in scene['nodes']:
        k,x,y,w,h=(n[j] for j in ['id','x','y','w','h'])
        role=n.get('role','unit')
        fill,color={'unit':('#E9F4F7','#155672'),'stage':('#F0F0FC','#514298'),'gate':('#FFF1D9','#925500'),
                    'terminal':('#E3F4EF','#066A58'),'unknown':('#F2F3F4','#526373')}[role]
        fill=n.get('fill',fill)
        need(re.fullmatch('#[0-9A-Fa-f]{6}',fill),'Invalid fill')
        ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0,rounding_size=9',
                     fc=fill,ec=color,lw=1.4,gid=k))
        title=(str(n['step']).zfill(2)+'  ' if 'step' in n else '')+n['label']
        detail=n.get('detail','')
        pad=54 if n.get('symbol') else 0
        if pad:
            import symbols
            symbols.place(ax,cells,n,color)
        for number,(ly,direction) in enumerate(channels(n)):
            mark=k+'-channel-'+str(number)
            dx=direction*(w/2-12)
            color_lane=STYLES['material'][0]
            ax.plot([x-dx,x+dx-8*direction],[ly,ly],lw=2.25,color=color_lane,gid=mark,zorder=2)
            ax.add_patch(Polygon([(x+dx,ly),(x+dx-11*direction,ly-5),(x+dx-11*direction,ly+5)],fc=color_lane,gid=mark+'-tip',zorder=2))
            side='east' if direction==1 else 'west'
            arrow=cell(mark,parent=k,vertex='1',connectable='0',style='shape=singleArrow;direction='+side+';arrowWidth=0.23;arrowSize=0.05;strokeColor=none;fillColor='+color_lane+';')
            ET.SubElement(arrow,'mxGeometry',x='12',y=str(ly-y+h/2-5),width=str(w-24),height='10',**{'as':'geometry'})
        tx=x+pad/2
        text(k+'-name',tx,y-11 if detail else y,title,15,w-12-pad,h-34 if detail else h-8,color,True,draw=False)
        if detail:text(k+'-detail',tx,y+min(h/2-19,24),detail,12,w-10-pad,20,draw=False)
        box(k,x,y,w,h,title+('\n'+detail if detail else ''),typeface+f'spacingLeft={pad};rounded=1;arcSize=16;fillColor={fill};strokeColor={color};fontColor={color};fontSize=14;fontStyle=1;','Units')
    for e in scene['edges']:
        connector(e['id'],plan['paths'][e['id']]['points'],e['kind'],e)
    tag_boxes=[]
    for k,val,x,y in plan['tags']:
        space=text(k+'-tag',x,y,val,12,min(x,W-x)*2,20,draw=False)
        need(85<=y<=plan['bottom']+10 and not any(abs(x-n['x'])<(space+n['w'])/2 and abs(y-n['y'])<10+n['h']/2 for n in scene['nodes']),'Move tag '+k+' with at')
        need(all(abs(x-X)>(space+span)/2+4 or abs(y-Y)>20 for X,Y,span in tag_boxes),'Overlapping tags '+k)
        need(not any(hits(i,j,(x,y,space+2,17)) for path in plan['paths'].values() for i,j in pairwise(path['points'])),'Tag on connector '+k)
        tag_boxes.append((x,y,space))
        box(k+'-tag',x,y,space+6,20,val,typeface+'text;fillColor=none;strokeColor=none;fontSize=12;align=center;')
    cols=plan['cols']
    for i,kind in enumerate(plan['kinds']):
        x=22+(i%cols)*W/cols
        y=plan['bottom']+38+32*(i//cols)
        connector('legend-'+kind,[(x,y),(x+46,y)],kind)
        text('key-'+kind,x+56,y,scene.get('legend',{}).get(kind,kind.title()),12,W/cols-82,20,left=True)
    for ext,meta in [('svg',{'Date':None}),('pdf',{'CreationDate':None}),('png',{})]:
        fig.savefig(out/('figure.'+ext),dpi=plan['dpi'],metadata=meta)
    plt.close(fig)
    ET.ElementTree(root).write(out/'figure.drawio',encoding='utf-8',xml_declaration=True)
    for f in ('route.py','verify.py','symbols.py'):
        shutil.copyfile(Path(__file__).with_name(f),out/f)
    from verify import check
    report=check(out,scene,archive)
    report.update(case_id=scene['case_id'],seconds=round(time.perf_counter()-start,3),
                  hashes={p.name:digest(p) for p in out.glob('figure.*')},uncertainty=scene.get('unknowns',[]))
    dump(out/'audit.json',report)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('scene','source','output'):parser.add_argument(name,type=Path)
    args=parser.parse_args()
    print(json.dumps(render(load(args.scene),args.source,args.output),ensure_ascii=False))
