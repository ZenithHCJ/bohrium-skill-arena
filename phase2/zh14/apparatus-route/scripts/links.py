"""Build a traceable editable topology from a small reviewed adjacency list."""
from plate import *
from collections import defaultdict,Counter
from decimal import Decimal
from itertools import combinations
from copy import deepcopy
PROFILE='apparatus'
styles={
 'sequence':('顺序',TEAL,'block'),'activation':('激活',TEAL,'block'),
 'inhibition':('抑制',RED,'bar'),'binding':('结合',BLUE,'none'),
 'association':('关联',MUTED,'none'),'positive':('正相关',TEAL,'none'),'negative':('负相关',RED,'none'),'transport':('转运',BLUE,'open'),
 'modification':('修饰','#7D4C97','diamond'),'effect':('影响',INK,'open')}
colors=[TEAL,BLUE,RED,'#7D4C97','#926100']
def norm(s):return ''.join(s.split()).replace('−','-')
def evidence(a,report):
    archive={}
    def hit(ref):
        f=a['source']
        if isinstance(ref,dict):f,ref=ref['file'],ref['at']
        path=Path(f)
        if f not in archive:
            if path.suffix.lower()=='.pdf':
                with pdf.open(path) as doc:pages=[p.get_text() for p in doc]
            else:pages=path.read_text(encoding='utf-8-sig').splitlines()
            archive[f]=(pages,digest(path))
        pages,h=archive[f]
        n,quote=ref if isinstance(ref,list) else (ref,None)
        need(type(n)==int and 1<=n<=len(pages),'Invalid physical line/page '+str(n))
        if path.suffix.lower()=='.pdf':need(quote,'PDF requires [physical page,exact quote]')
        if quote is None:quote=pages[n-1].strip()
        need(norm(quote) and norm(quote) in norm(pages[n-1]),'Missing source text at '+str(ref))
        return dict(file=f,sha256=h,position=n,quote=quote,unit='page' if path.suffix.lower()=='.pdf' else 'line')
    return hit

def parse(a,r):
    hit=evidence(a,r);nodes={};links=[];kinds={}
    for key,record in a['nodes'].items():
        need(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',key) and isinstance(record,list) and len(record) in (2,3),'Node needs id and [name,ref,optional subtitle]')
        label,ref,*extra=record
        need(isinstance(label,str) and label.strip() and (not extra or extra[0].strip()),'Check label '+key)
        nodes[key]=dict(label=label,subtitle=extra[0] if extra else '',source=hit(ref),svg='n-'+key)
    need(1<=len(nodes)<=30,'Use 1 to 30 nodes per sheet')
    for i,(sr,tr,action,ref) in enumerate(a['edges'],1):
        u,sep,op=sr.partition(':');v,sep2,ip=tr.partition(':')
        need(u in nodes and v in nodes and u!=v,'Unknown endpoint or self loop. Use separate states for transitions.')
        need((not sep or op.strip()) and (not sep2 or ip.strip()),'Empty port')
        prop=action.endswith('?');kind=action[:-1] if prop else action
        need(kind.strip() and '?' not in kind,'Missing or ambiguous edge kind')
        if PROFILE=='apparatus':
            need(kind in kinds or len(kinds)<len(colors),'Split carrier groups')
            if kind not in kinds:kinds[kind]=(kind,colors[len(kinds)],'block')
        else:
            need(kind in styles,'Select a documented relation type')
            kinds[kind]=styles[kind]
        item=dict(start=u,end=v,from_port=op,to_port=ip,kind=kind,proposed=prop,source=hit(ref),svg=f'e{i}')
        need(not any(all(prior[f]==item[f] for f in ('start','end','from_port','to_port','kind','proposed')) for prior in links),'Duplicate edge')
        if PROFILE=='apparatus':
            for port in (op,ip):
                need(not port or norm(port) in norm(item['source']['quote']),'Port missing from source '+port)
        links.append(item)
    lanes=[]
    for name,keys,*ref in a.get('lanes',[]):
        need(len(ref)<=1 and keys and isinstance(keys,list),'Each lane needs members')
        lanes.append(dict(label=name,keys=keys,source=hit(ref[0]) if ref else None,role='source' if ref else 'layout'))
    if not lanes:
        # Ranks are graphic placement only. Break cycles in input order, never reverse an edge.
        pending=list(nodes);rank={}
        while pending:
            available=[k for k in pending if not any(e['end']==k and e['start'] in pending for e in links)]
            group=(available or pending)[:1] if not available else available[:5]
            if not links:group=pending[:4]
            lanes.append(dict(label='',keys=group,source=None,role='layout'))
            for k in group:pending.remove(k)
    need(Counter(k for g in lanes for k in g['keys'])==Counter(nodes.keys()),'Use each node once in lanes')
    need(len(lanes)<=8,'Split into panels or supply lanes')
    if a.get('scale'):
        scale=a['scale'];unit=scale['unit'];bound=Decimal(str(scale['limit']))
        need(unit.strip() and bound.is_finite() and bound>0 and scale['values'],'Need named quantity and positive symmetric limit')
        for k,(raw,ref) in scale['values'].items():
            src=hit(ref);need(k in nodes,'Unknown scale node '+k)
            if raw is None:
                c='#E4E9EC';txt='NA'
            else:
                txt=str(raw);val=Decimal(txt.replace('−','-'))
                need(val.is_finite() and abs(val)<=bound,'Numeric color outside scale '+k)
                pattern=r'(?<![\d.+-])'+re.escape(txt.replace('−','-'))+r'(?![\d.])'
                need(re.search(pattern,src['quote'].replace('−','-')),'Value not found at its source '+txt)
                end=(116,180,223) if val>=0 else (246,158,107)
                c='#'+''.join('%02X'%round(255+(p-255)*float(abs(val)/bound)) for p in end)
            nodes[k]['number']=dict(value=txt,unit=unit,source=src,color=c)
        r['scale']=dict(unit=unit,limit=str(bound))
    r.update(nodes=nodes,edges=links,lanes=lanes)
    if a.get('preserve'):
        prior=json.loads(Path(a['preserve']).read_text(encoding='utf-8-sig'))
        old_edges=[{k:v for k,v in e.items() if k not in ('points','ports')} for e in prior['edges']]
        need(nodes==prior['nodes'] and links==old_edges and r.get('scale')==prior.get('scale'),'Source or topology changed during a layout-only edit')
        need(sorted((k,g['label'],str(g['source'])) for g in lanes for k in g['keys'] if g['source'])==
             sorted((k,g['label'],str(g['source'])) for g in prior['lanes'] for k in g['keys'] if g['source']),'Membership changed')
        r['previous_sha256']=digest(a['preserve'])
    return nodes,links,lanes,kinds

def route(links,loc,w,h,gap,dy):
    # Allocate a unique vertical rail in each gutter and a horizontal track in a clear row gap.
    ports=defaultdict(list);order=[];gutters=defaultdict(list);tracks=defaultdict(list)
    for i,e in enumerate(links):
        x,y,c,row=loc[e['start']];u,v,col,end=loc[e['end']]
        sd=1 if c<col else 0
        if c==col:
            sides=[loc[q][2] for t in links for q in (t['start'],t['end'])
                   if t['start'] in (e['start'],e['end']) or t['end'] in (e['start'],e['end'])]
            sd=int(sum(a>c for a in sides)<=sum(a<c for a in sides))
        td=sd if c==col else 1-sd
        for k,side,sign in [(e['start'],sd,0),(e['end'],td,1)]:ports[k,side].append((i,sign))
        rail1=c+sd;rail2=col+td
        gutters[rail1].append((i,0))
        if rail2!=rail1:gutters[rail2].append((i,1))
        g=min(row,end)+1
        if rail2!=rail1:
            if row==end and row>0 and len(tracks[row])<len(tracks[g]):g=row
            tracks[g].append(i)
        order.append((sd,td,rail1,rail2,g))
    def approach(pair):
        # Sort by the adjacent segment, including the chosen bypass track.
        i,incoming=pair
        _,_,near,far,track=order[i]
        row=loc[links[i]['start' if incoming else 'end']][3]
        return (track-0.5 if near!=far else row,i)
    for group in ports.values():
        group.sort(key=approach)
    def offset(lst,key,total):
        need(len(lst)<=int(total/12)-1,'Crowded port bank; split lane or change order')
        return round((lst.index(key)+1)*total/(len(lst)+1),3)
    horizontal=defaultdict(list)
    for i,(e,(sd,td,rail1,rail2,g)) in enumerate(zip(links,order)):
        x,y,c,row=loc[e['start']];u,v,col,end=loc[e['end']]
        sy=offset(ports[e['start'],sd],(i,0),h)
        ty=offset(ports[e['end'],td],(i,1),h)
        # For opposite port banks never let an elbow sit on another track.
        for sign,bank,base,off in ((0,rail1,y,sy),(1,rail2,v,ty)):
            if sign and rail1==rail2 and base+off==y+sy:continue
            free=next((off+delta for delta in (0,-9,9,-12,12,-18,18,-24,24,-33,33)
                       if 10<=off+delta<=h-10 and all(abs(base+off+delta-t)>8 for t in horizontal[bank])),None)
            need(free is not None,'Port congestion. Move a device or separate the shared bank.')
            horizontal[bank].append(base+free)
            if sign:ty=free
            else:sy=free
        A=(x+sd*w,y+sy);B=(u+td*w,v+ty)
        xx=rail1*(w+gap)+offset(gutters[rail1],(i,0),gap)
        pts=[A]
        if rail1==rail2:
            if A[1]!=B[1]:pts.extend([(xx,A[1]),(xx,B[1])])
        else:
            uu=rail2*(w+gap)+offset(gutters[rail2],(i,1),gap)
            yy=y-row*dy+g*dy-(dy-h)+offset(tracks[g],i,dy-h)
            pts.extend([(xx,A[1]),(xx,yy),(uu,yy),(uu,B[1])])
        pts.append(B)
        need(math.dist(pts[-1],pts[-2])>=12,'Port clearance')
        e.update(points=pts,ports=[sd,sy/h,td,ty/h])
def paint(a,r,d):
    nodes,links,lanes,kinds=parse(a,r)
    w,h,gap,dy=218,90,108,196
    top=163;rows=max(len(g['keys']) for g in lanes)
    W=max(840,(w+gap)*len(lanes)+gap)
    legend=list(kinds.values())+([('虚线 · 待验证',MUTED,'dashed')] if any(e['proposed'] for e in links) else [])
    lcols=max(1,(W-70)//218);bottom=top+dy*rows+14
    indexed=[e for e in links if e['from_port'] or e['to_port']]
    table_y=bottom+math.ceil(len(legend)/lcols)*40
    H=table_y+68+(46 if 'scale' in r else 0)+32*len(indexed)
    p=Plate(W,H);loc={}
    mx=ET.Element('mxfile');model=obj(obj(mx,'diagram',name='Figure',id='figure'),'mxGraphModel',pageWidth=W,pageHeight=H)
    cells=obj(model,'root');obj(cells,'mxCell',id='0');obj(cells,'mxCell',id='1',parent='0')
    def cell(key,label,x,y,width,height,style):
        el=obj(cells,'mxCell',id=key,value=label,style=style+';html=0;whiteSpace=wrap;',vertex='1',parent='1')
        obj(el,'mxGeometry',x=x,y=y,width=width,height=height,**{'as':'geometry'})
    def label(k,x,y,s,n,space,c=INK,b=False):
        p.text(k,x,y,s,n,space,c,b)
        cell(k,s,x,y-n,space,n+6,f'text;strokeColor=none;fillColor=none;align=left;fontSize={n};fontColor={c}')
    label('heading',36,47,a['title'],29,W-72,INK,True)
    p.box(36,66,W-72,3,TEAL)
    for i,g in enumerate(lanes):
        x=gap+i*(w+gap)
        if g['label']:
            p.box(x-16,92,w+32,bottom-108,'#F2F6F8')
            cell('lane'+str(i),'',x-16,92,w+32,bottom-108,'strokeColor=none;fillColor=#F2F6F8')
            label('group'+str(i),x,126,g['label'],20,w,TEAL,True)
        for j,k in enumerate(g['keys']):
            y=top+j*dy
            loc[k]=(x,y,i,j);rec=nodes[k];key=rec['svg']
            val=rec.get('number');fill=val['color'] if val else ('#FFFFFF' if g['label'] else '#EDF4F7')
            p.box(x,y,w,h,fill,key,INK)
            sub=' · '.join(t for t in [rec['subtitle'],val['value'] if val else ''] if t)
            p.text('name-'+k,x+w/2,y+(36 if sub else 52),rec['label'],22,w-20,INK,True,True)
            if sub:p.text('note-'+k,x+w/2,y+67,sub,17,w-18,INK,False,True)
            cell(key,rec['label']+('\n'+sub if sub else ''),x,y,w,h,f'strokeColor={INK};fillColor={fill};fontSize=18;fontColor={INK}')
    route(links,loc,w,h,gap,dy)
    r['crossings']=[]
    for e,f in combinations(links,2):
        for a1,b1 in zip(e['points'],e['points'][1:]):
            for a2,b2 in zip(f['points'],f['points'][1:]):
                if (a1[0]==b1[0])==(a2[0]==b2[0]):
                    t=int(a1[0]==b1[0])
                    if a1[1-t]==a2[1-t]:
                        need(min(max(a1[t],b1[t]),max(a2[t],b2[t]))<max(min(a1[t],b1[t]),min(a2[t],b2[t])),'Shared segment; separate lanes')
                    continue
                (j,k),(l,m)=((a1,b1),(a2,b2)) if a1[1]==b1[1] else ((a2,b2),(a1,b1))
                if min(j[0],k[0])<l[0]<max(j[0],k[0]) and min(l[1],m[1])<j[1]<max(l[1],m[1]):
                    r['crossings'].append([e['svg'],f['svg'],l[0],j[1]])
    def line(key,points,color,tip,dashed):
        x,y=points[-1];direction=1 if points[-2][0]<x else -1
        p.path(points,WHITE,8)
        p.path(points,color,3,key,dashed)
        if tip in ['none','dashed']:return
        X=x-12*direction
        pt=[(X,y-7),(x,y),(X,y+7)]
        if tip=='bar':pt=[(x,y-10),(x,y+10)]
        if tip=='diamond':pt.extend([(x-22*direction,y),pt[0]])
        p.path(pt,color,2.8,key+'-tip',False,tip=='block')
    for e in links:
        key=e['svg'];front='n-'+e['start'];back='n-'+e['end']
        _,color,tip=kinds[e['kind']]
        line(key,e['points'],color,tip,e['proposed'])
        sx,sy,tx,ty=e['ports']
        mxend={'bar':'ERone','block':'block','open':'open','none':'none','diamond':'diamondThin'}[tip]
        sty=f'edgeStyle=none;strokeColor={color};strokeWidth=3;exitX={sx};exitY={sy};entryX={tx};entryY={ty};endArrow={mxend};endFill={int(tip=="block")};dashed={int(e["proposed"])};'
        edge=obj(cells,'mxCell',id=key,edge=1,parent=1,source=front,target=back,style=sty,**{'data-kind':e['kind'],'data-out':e['from_port'],'data-in':e['to_port']})
        geom=obj(edge,'mxGeometry',relative=1,**{'as':'geometry'})
        arr=obj(geom,'Array',**{'as':'points'})
        for X,Y in e['points'][1:-1]:obj(arr,'mxPoint',x=X,y=Y)
    for i,(s,c,tip) in enumerate(legend):
        x=38+i%lcols*218;y=bottom+17+i//lcols*40
        line('sample'+str(i),[(x,y),(x+42,y)],c,tip,tip=='dashed')
        tipname={'bar':'ERone','block':'block','open':'open','none':'none','diamond':'diamondThin','dashed':'none'}[tip]
        icon=obj(cells,'mxCell',id='sample'+str(i),edge=1,parent=1,style=f'strokeColor={c};strokeWidth=3;endArrow={tipname};endFill={int(tip=="block")};dashed={int(tip=="dashed")};')
        geom=obj(icon,'mxGeometry',relative=1,**{'as':'geometry'})
        for key,xx in [('sourcePoint',x),('targetPoint',x+42)]:
            obj(geom,'mxPoint',x=xx,y=y,**{'as':key})
        label('legend'+str(i),x+55,y+6,s,17,157,c)
    for i,e in enumerate(indexed):
        def endpoint(node,port):
            return nodes[node]['label']+(' / '+port if port else '')
        desc=endpoint(e['start'],e['from_port'])+'   →   '+endpoint(e['end'],e['to_port'])
        label('io'+str(i),36,table_y+22+32*i,desc+'     ·     '+e['kind']+('（待验证）' if e['proposed'] else ''),18,W-75,kinds[e['kind']][1])
    if 'scale' in r:
        st=r['scale'];b=st['limit']
        label('units',38,H-78,st['unit']+'   ·   颜色深浅随绝对值增加',18,355)
        for i,(value,color) in enumerate([('−'+b,'#F69E6B'),('0',WHITE),('+'+b,'#74B4DF'),('NA','#E4E9EC')]):
            x=400+i*104
            p.box(x,H-96,24,22,color,'swatch'+str(i),MUTED)
            label('tick'+str(i),x+30,H-78,value,17,70)
            cell('square'+str(i),'',x,H-96,24,22,'fillColor='+color)
    label('credit',36,H-26,a.get('credit',Path(a['source']).name)+('   ·   交叉处不连接' if r['crossings'] else ''),17,W-72,MUTED)
    root=p.export(d,r,a.get('dpi',144))
    ET.ElementTree(mx).write(d/'figure.drawio',encoding='utf-8',xml_declaration=True)
    svg={el.get('id'):el for el in root if el.get('id')}
    native={el.get('id'):el for el in ET.parse(d/'figure.drawio').iter('mxCell')}
    for key,node in nodes.items():
        need(svg['name-'+key].text==node['label'] and native[node['svg']].get('value').splitlines()[0]==node['label'],'Label drift '+key)
        if 'number' in node:need(svg[node['svg']].get('fill')==node['number']['color'],'Mismatched scale')
    for e in links:
        key=e['svg'];edge=native[key]
        need(edge.get('source')=='n-'+e['start'] and edge.get('target')=='n-'+e['end'],'draw.io endpoint mismatch')
        need(svg[key].get('points')==fmt(e['points']) and svg[key].get('stroke')==kinds[e['kind']][1],'Route mismatch')
        need(bool(svg[key].get('stroke-dasharray'))==e['proposed'],'Uncertainty changed')
        need((key+'-tip' in svg)==(kinds[e['kind']][2]!='none'),'Wrong endpoint mark')
    r['sha256']['figure.drawio']=digest(d/'figure.drawio')
    r['review'].append('draw.io uses native shapes. Fine line endings and typography can vary by editor.')
    save(d/'provenance.json',r)
if __name__=='__main__':
    request,out,report=job()
    paint(request,report,out)

