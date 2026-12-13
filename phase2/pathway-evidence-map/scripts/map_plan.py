"""Render a reviewed panel plan. Usage: map_plan.py source.txt plan.txt new_dir"""
import sys,math,re,hashlib
from matplotlib.patches import Circle
from pathlib import Path
from itertools import pairwise
import panels as p

SIDES={'L':(-1,0),'R':(1,0),'T':(0,-1),'B':(0,1)}
NAMES=dict(activation='Activation',inhibition='Inhibition',binding='Binding',
           modification='Modification',effect='Influence',transport='Transport',
           release='Release',retention='Retention',sequence='Sequence')


def read(path):
    nodes={};edges=[];groups=[];title=sub='';notes=[];identities={}
    for raw in Path(path).read_text(encoding='utf-8-sig').splitlines():
        s=raw.strip()
        if not s or s.startswith('#'):continue
        op,_,v=s.partition(' ')
        if op=='!':title=v
        elif op==':':sub=v
        elif op=='?':notes.append(v)
        elif op=='=':
            identity,*ids=v.split()
            if not ids:raise ValueError('Missing occurrences for '+identity)
            for key in ids:
                if key in identities:raise ValueError('Two identities for '+key)
                identities[key]=identity
        elif op=='@':groups.append([v,0])
        elif op=='>':
            ref,a,kind,b,act=v.split(maxsplit=4)
            edges.append((int(ref),a,kind.rstrip('?'),b,act,kind.endswith('?')))
        else:
            ref,col,row,color,label=v.split(maxsplit=4)
            col,row=int(col),int(row)
            if not groups or not 0<=col<4 or not 0<=row<20 or op in nodes:raise ValueError('Panel, index or ID: '+s)
            groups[-1][1]=max(groups[-1][1],row+1)
            nodes[op]=(int(ref),len(groups)-1,col,row,color,label.replace('|','\n'))
    if not title or not nodes or not edges or any(not n for _,n in groups):raise ValueError('Incomplete plan')
    if set(identities)-nodes.keys():raise ValueError('Unknown occurrence')
    return title,sub,groups,nodes,edges,notes,identities


def hit(a,b,rect):
    x,y,w,h=rect
    return min(a[0],b[0])<x+w and max(a[0],b[0])>x and min(a[1],b[1])<y+h and max(a[1],b[1])>y


def route(a,b,boxes,tracks,used):
    def ports(k):
        for f in (.5,.28,.72):
            for side,(dx,dy) in SIDES.items():
                uv=((dx+1)/2 if dx else f,(dy+1)/2 if dy else f)
                point=p.port(k,uv)[0]
                if point not in used:yield point,uv,(dx,dy)
    best=None
    for x,u,r in ports(a):
        for y,v,s in ports(b):
            i,j=x;l,m=y
            options=[[],[(i,m)],[(l,j)]]
            for axis in [(i+l)/2,i+r[0]*30,l+s[0]*30,31,1169]:
                options.append([(axis,j),(axis,m)])
            for axis in [(j+m)/2,j+r[1]*38,m+s[1]*38,min(j,m)-64,max(j,m)+64]:
                options.append([(i,axis),(l,axis)])
            for bends in options:
                pts=[x,*bends,y]
                if any(not 24<=X<=1176 or not 116<=Y<=p.H-80 for X,Y in bends):continue
                if any(sum((d-c)*z for c,d,z in zip(origin,adj,normal))<=0 for origin,adj,normal in [(x,pts[1],r),(y,pts[-2],s)]):continue
                segs=list(pairwise(pts))
                if any((X==U)==(Y==V) or abs(X-U)+abs(Y-V)<20 for (X,Y),(U,V) in segs):continue
                score=sum(math.dist(P,Q) for P,Q in segs)+65*len(bends)+sum(int(.5 not in val)*12 for val in (u,v))
                if best and score>=best[0]:continue
                if any(hit(P,Q,box) for P,Q in segs for box in boxes):continue
                bad=False
                for P,Q in segs:
                    for A,B in tracks:
                        if (P[0]==Q[0])==(A[0]==B[0]):
                            axis=int(P[0]!=Q[0]);other=1-axis
                            if abs(P[axis]-A[axis])<8 and max(min(P[other],Q[other]),min(A[other],B[other]))<=min(max(P[other],Q[other]),max(A[other],B[other])):bad=True
                        elif all(max(min(P[z],Q[z]),min(A[z],B[z]))<=min(max(P[z],Q[z]),max(A[z],B[z])) for z in (0,1)):
                            cross=(P[0],A[1]) if P[0]==Q[0] else (A[0],P[1])
                            if min(math.dist(T,cross) for T in (P,Q,A,B))<21:bad=True
                            score+=600
                if not bad and (not best or score<best[0]):best=score,u,v,bends,segs
    if best is None:raise ValueError('No clear lane between '+a+' and '+b+'. Split into panels or use explicit ports.')
    _,u,v,bends,segs=best
    used.update([segs[0][0],segs[-1][1]])
    tracks.extend(segs)
    return u,v,bends


def draw(source,plan,dest,case_id='Map',dpi=120):
    title,sub,groups,nodes,edges,notes,identities=read(plan)
    kinds=list(dict.fromkeys(k for _,_,k,_,_,_ in edges))
    legend=[(k,NAMES[k]) for k in kinds]
    if any(e[-1] for e in edges):legend.append(('effect?','Dashed: proposed'))
    height=135+sum(70+136*n for _,n in groups)+68*math.ceil(len(legend)/4)
    if height>4100:raise ValueError('Split large figure')
    p.start(case_id,title,sub or 'Schematic',height,source,dest,reviewed=True)
    p.m['plan_sha256']=hashlib.sha256(Path(plan).read_bytes()).hexdigest()
    p.m['crossings']=[]
    p.m['legend']=[dict(kind=k,caption=t) for k,t in legend]
    boxes=[];top=115;occupied=set()
    for index,(heading,rows) in enumerate(groups):
        p.panel('panel_'+str(index),18,top,1164,60+136*rows,heading)
        boxes.append((29,top+14,min(1120,p.fonts[1].getlength(heading)*.21+28),36))
        for k,(ref,group,col,row,color,text) in nodes.items():
            if group!=index:continue
            if (group,col,row) in occupied:raise ValueError('Occupied cell '+k)
            occupied.add((group,col,row))
            x,y=171+286*col,top+124+136*row
            palette,_,role=color.partition(':')
            p.n(k,ref,text,x,y,224,74,p=palette,ty=role or 'entity',fs=16,identity=identities.get(k))
            boxes.append(p.geo[k])
        top+=70+136*rows
    tracks=[];used=set()
    for i,(ref,a,kind,b,act,q) in enumerate(edges):
        if ref<=0 or a==b or a not in nodes or b not in nodes:raise ValueError('Check '+a+' and '+b)
        prior=len(tracks)
        u,v,bends=route(a,b,boxes,tracks,used)
        for P,Q in tracks[prior:]:
            for A,B in tracks[:prior]:
                if (P[0]==Q[0])==(A[0]==B[0]):continue
                if not all(max(min(P[z],Q[z]),min(A[z],B[z]))<=min(max(P[z],Q[z]),max(A[z],B[z])) for z in (0,1)):continue
                cross=(P[0],A[1]) if P[0]==Q[0] else (A[0],P[1])
                p.m['crossings'].append(dict(at=cross,over='link_'+str(i+1)))
                p.ax.add_patch(Circle(cross,6,facecolor='white',edgecolor='none',zorder=3))
        p.cond='panel_'+str(nodes[a][1])
        p.e('link_'+str(i+1),ref,a,b,act,kind,u,v,bends,q=q)
        cell=p.rt.find(f'mxCell[@id="link_{i+1}"]')
        cell.set('style',cell.get('style')+'jumpStyle=gap;jumpSize=10;')
    for i in range(0,len(legend),4):p.legend(top+34+68*(i//4),legend[i:i+4])
    p.m['limitations']=notes
    p.finish(int(dpi))
    print(len(nodes),'nodes',len(edges),'edges')


if __name__=='__main__':draw(*sys.argv[1:])
