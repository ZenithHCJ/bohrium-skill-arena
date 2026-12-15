"""Build a traceable editable topology from a small reviewed adjacency list."""
from plate import *
from collections import defaultdict,Counter
from decimal import Decimal,InvalidOperation
from itertools import combinations
from unicodedata import east_asian_width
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
        if not a.get('strict') and not a.get('preserve'):
            if isinstance(n,str) and n.strip().isdecimal():
                report['repairs'].append(['index',n,int(n)]);n=int(n)
            if isinstance(quote,str) and len(norm(quote))>=8 and (type(n)!=int or not 1<=n<=len(pages) or norm(quote) not in norm(pages[n-1])):
                matches=[j for j,v in enumerate(pages,1) if norm(quote) in norm(v)]
                if len(matches)==1:
                    report['repairs'].append(['unique quote',f,n,matches[0]]);n=matches[0]
        need(type(n)==int and 1<=n<=len(pages),'Invalid physical line/page '+str(n))
        if path.suffix.lower()=='.pdf':need(quote,'PDF requires [physical page,exact quote]')
        if quote is None:quote=pages[n-1].strip()
        need(norm(quote) and norm(quote) in norm(pages[n-1]),'Missing source text at '+str(ref))
        return dict(file=f,sha256=h,position=n,quote=quote,unit='page' if path.suffix.lower()=='.pdf' else 'line')
    return hit

def check_connection(left,right,op,ip,text):
    """Interpret only explicit direction markers and named endpoints."""
    def token(name):
        return r'(?<![A-Za-z0-9_])'+re.escape(name)+r'(?![A-Za-z0-9_])'
    def has(label,s):return bool(re.search(token(label),s))
    def owns(label,port,s):
        return has(label,s) and (not port or has(port,s))
    direct=(r'(?<![<←])(?:->|→|⇒)|输出(?:信号)?(?:给|到|至)|(?:发送|传输|传送|输送|通往|输出|流向|传递)[^，,。；;]{0,10}?(?:给|到|至)'
            r'|(?:回接|连接至|接到|接入|流向|接至|至|端接|接)(?!口|收|头|点)|\b(?:to|feeds|drives|sends to)\b')
    reverse=r'(?:←|<-)(?!>)|接收自|来自|接收来自|\b(?:from|receives from)\b'
    conclusions=[]
    for piece in re.split(r'[，,；;。！？\n]',text):
        if not piece.strip() or re.search('双向|互联|↔|⇄|<->|bidirectional',piece,re.I):continue
        if op and ip and '分别' in piece and all(has(p,piece) for p in (op,ip)):
            a,b=piece.split('分别',1)
            # Only pair explicit, equally sized lists of numbered interface tokens.
            ports=lambda v:re.findall(r'(?<!\w)([A-Za-z_]+\d+)(?!\w)',v)
            aa,bb=ports(a),ports(b)
            if len(aa)==len(bb)>1 and op in aa and ip in bb:
                need(aa.index(op)==bb.index(ip),'Mismatched parallel port pair')
                conclusions.append(True)
            continue
        if not (has(left,piece) and has(right,piece)):continue
        if re.search(r'禁止|不得|不接|未接|未连接|\bnot connected\b',piece,re.I):
            if all(not p or has(p,piece) for p in (op,ip)):raise ValueError('Connection is explicitly negated')
            continue
        if op and ip and not (has(op,piece) and has(ip,piece)):continue
        if re.search(r'先\s*'+token(right)+r'\s*(?:再|后|然后)\s*'+token(left),piece):conclusions.append(False)
        for regex,back in [(direct,False),(reverse,True)]:
            for marker in re.finditer(regex,piece,re.I):
                before,after=piece[:marker.start()],piece[marker.end():]
                if back:before,after=after,before
                if has(left,before) and has(right,after):
                    conclusions.append(owns(left,op,before) and owns(right,ip,after))
                elif has(right,before) and has(left,after):
                    conclusions.append(False)
    if not op and not ip:
        if re.search(r'先\s*'+token(right)+r'\s*[，,]?\s*(?:再|后|然后|随后)\s*'+token(left),text):
            conclusions.append(False)
    need(not conclusions or all(conclusions),'Direction or port ownership conflicts with source')
    return bool(conclusions)

def check_flow(left,right,kind,quote,op,ip):
    """Use ordered transitions only for literal, unambiguous step lists."""
    if not op and not ip:
        for clause in re.split(r'[；;。\n]',quote):
            if clause.count(left)!=1 or clause.count(right)!=1:continue
            if not re.search(r'先|首先|第一步',clause):continue
            parts=re.split(r'[,，]\s*(?:然后|再|随后|接着|最后|最终)',clause)
            src=[j for j,t in enumerate(parts) if left in t]
            dst=[j for j,t in enumerate(parts) if right in t]
            if len(src)==len(dst)==1 and src!=dst:
                need(src[0]<dst[0],'Source step order conflicts with the proposed link')
    elif op and ip:
        carriers=[r'信号|电压|数据|记录|采集|控制|通信|signal|data|clock',r'冷却水|液路|溶液|液体|water|coolant|liquid',
                  r'气体|气路|氮气|空气|\bgas\b|\bair\b',r'光路|光束|光纤|\boptical\b|\blight\b']
        kinds=lambda t:{i for i,pat in enumerate(carriers) if re.search(pat,t,re.I)}
        pair=[t for t in re.split(r'[，,；;。\n]',quote) if op in t and ip in t]
        if len(pair)==1:
            # Device names themselves are not evidence for a particular medium.
            explicit=kinds(pair[0].replace(left,'').replace(right,''))
            if len(explicit)==len(kinds(kind))==1:need(kinds(kind)==explicit,'Check carrier against the wiring statement')

def check_statement(kind,left,right,text,op,ip):
    clauses=[x for x in re.split(r'[;；。!！?？\n]|\.\s+',text) if x.strip()]
    joint=[x for x in clauses if left in x and right in x]
    if PROFILE=='apparatus':
        # Match port tokens in the clause containing both named endpoints.
        for port in (op,ip):
            if not port:continue
            token=r'(?<![A-Za-z0-9_])'+re.escape(port)+r'(?![A-Za-z0-9_])'
            need(any(re.search(token,v) for v in (joint or clauses)),'Port missing from matching statement '+port)
        if op and ip and joint:
            patterns=[r'(?<![A-Za-z0-9_])'+re.escape(p)+r'(?![A-Za-z0-9_])' for p in (op,ip)]
            need(any(all(re.search(q,x) for q in patterns) for x in joint),'Check the endpoint pair in the source')
    if len(joint)!=1 or left==right:return
    part=joint[0]
    if kind in ('positive','negative'):
        pos=bool(re.search(r'正相关|positiv(?:e|ely)\s+correlat',part,re.I))
        neg=bool(re.search(r'负相关|负向相关|(?:negativ(?:e|ely)\s+|anti[- ]?)correlat',part,re.I))
        need(not (pos!=neg and pos!=(kind=='positive')),'Check correlation sign against source')
    if kind=='sequence' and part.count(left)==part.count(right)==1:
        backwards=re.escape(right)+r'\s*(?:→|->|随后|之后|完成后|后[，,]?\s*(?:再|重新)?|before\s+|followed by\s+)'+re.escape(left)
        need(not re.search(backwards,part,re.I),'Explicit sequence in source runs the other way')

def parse(a,r):
    hit=evidence(a,r);nodes={};links=[];kinds={}
    auto=not a.get('strict') and not a.get('preserve')
    for key,record in a['nodes'].items():
        need(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',key) and isinstance(record,list) and len(record) in (2,3),'Node needs id and [name,ref,optional subtitle]')
        label,ref,*extra=record
        need(isinstance(label,str) and label.strip() and (not extra or extra[0].strip()),'Check label '+key)
        try:source=hit(ref)
        except (ValueError,FileNotFoundError,KeyError,TypeError) as exc:
            issue(a,r,'node '+key,exc,record);continue
        nodes[key]=dict(label=label,subtitle=extra[0] if extra else '',source=source,svg='n-'+key)
    need(nodes,'No verified nodes. Check source files, lines and quotes in pending.')
    need(len(nodes)<=30,'Split the graph into sheets of at most 30 nodes')
    seen=set()
    for i,record in enumerate(a['edges'],1):
        try:
            sr,tr,action,ref=record
            u,sep,op=sr.partition(':');v,sep2,ip=tr.partition(':')
            need(u in nodes and v in nodes and u!=v,'Check endpoints or model separate states')
            need((not sep or op.strip()) and (not sep2 or ip.strip()),'Empty port')
            prop=action.endswith('?');kind=action[:-1] if prop else action
            need(kind.strip() and '?' not in kind,'Missing or ambiguous edge kind')
            source=hit(ref)
            check_statement(kind,nodes[u]['label'],nodes[v]['label'],source['quote'],op,ip)
            if PROFILE=='apparatus':
                check_flow(nodes[u]['label'],nodes[v]['label'],kind,source['quote'],op,ip)
                directed=check_connection(nodes[u]['label'],nodes[v]['label'],op,ip,source['quote'])
                if not directed:r['review'].append('Check direction and carrier against original for edge '+str(i))
                need(kind in kinds or len(kinds)<len(colors),'Split carrier groups')
                if kind not in kinds:kinds[kind]=(kind,colors[len(kinds)],'block')
            else:
                need(kind in styles,'Select a documented relation type')
                kinds[kind]=styles[kind]
            key=(u,v,op,ip,kind,prop)
            if key in seen:
                if auto and any(e['source']==source and (e['start'],e['end'],e['from_port'],e['to_port'],e['kind'],e['proposed'])==key for e in links):
                    r['repairs'].append(['exact duplicate edge',i]);continue
                raise ValueError('Duplicate connection. Review source records.')
            seen.add(key)
            links.append(dict(start=u,end=v,from_port=op,to_port=ip,kind=kind,proposed=prop,source=source,svg=f'e{i}'))
        except (ValueError,FileNotFoundError,KeyError,TypeError,AttributeError) as exc:
            issue(a,r,'edge '+str(i),exc,record)
    if len(nodes)>1 and links:
        connected={e[k] for e in links for k in ('start','end')}
        loose=[node for node in nodes if node not in connected]
        if loose:
            r['review'].append('No link for '+', '.join(loose)+'. Check scope and any omitted branch against the source.')
            if a.get('require_connected') and not r['pending']:
                issue(a,r,'connection coverage','Confirm missing connections. Do not invent a wire.',loose)
    lanes=[];assigned=set()
    for name,keys,*ref in a.get('lanes',[]):
        need(len(ref)<=1 and isinstance(keys,list),'Each lane needs members')
        if auto:
            cleaned=[k for k in dict.fromkeys(keys) if k in nodes and k not in assigned]
            if cleaned!=keys:
                if ref:issue(a,r,'membership '+name,'Conflicting or missing member',keys)
                else:r['repairs'].append(['layout',keys,cleaned])
            keys=cleaned
            if not keys:continue
        need(keys,'Each lane needs members')
        assigned.update(keys)
        try:src=hit(ref[0]) if ref else None
        except (ValueError,FileNotFoundError,KeyError,TypeError) as exc:
            issue(a,r,'lane '+name,exc,ref);name='';src=None
        lanes.append(dict(label=name,keys=keys,source=src,role='source' if src else 'layout'))
    if auto and lanes and assigned!=set(nodes):
        missing=[k for k in nodes if k not in assigned]
        lanes.append(dict(label='',keys=missing,source=None,role='layout'))
        r['repairs'].append(['placed separately',missing])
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
        rawmap={}
        for k,pair in scale['values'].items():
            try:
                raw,ref=pair;src=hit(ref);need(k in nodes,'Unknown scale node '+k)
                val=None
                if raw is not None:
                    txt=str(raw);val=Decimal(txt.replace('−','-'))
                    need(val.is_finite(),'Non-finite scale value')
                    pattern=r'(?<![\d.+-])'+re.escape(txt.replace('−','-'))+r'(?![\d.])'
                    need(re.search(pattern,src['quote'].replace('−','-')),'Value not found at source')
                    if abs(val)>bound:
                        need(auto and not scale.get('locked'),'Numeric color outside locked scale '+k)
                        r['repairs'].append(['symmetric limit',str(bound),str(abs(val))]);bound=abs(val)
                rawmap[k]=(raw,src,val)
            except (ValueError,FileNotFoundError,KeyError,TypeError,InvalidOperation) as exc:
                issue(a,r,'scale '+k,exc,pair)
        for k,(raw,src,val) in rawmap.items():
            if val is None:
                c='#E4E9EC';txt='NA'
            else:
                txt=str(raw)
                end=(116,180,223) if val>=0 else (246,158,107)
                c='#'+''.join('%02X'%round(255+(p-255)*float(abs(val)/bound)) for p in end)
            nodes[k]['number']=dict(value=txt,unit=unit,source=src,color=c)
        if rawmap:r['scale']=dict(unit=unit,limit=str(bound))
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
            if row==end==0 and col<c:g=0
            elif row==end and row>0 and len(tracks[row])<len(tracks[g]):g=row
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
    # Fan-outs need nested elbows. For a downward path starting on the
    # left the lowest wire turns first. Reverse the order on the way up.
    for bank,wires in gutters.items():
        if len(wires)<3 or any(order[i][2]!=order[i][3] for i,_ in wires):continue
        def rail(pair):
            i=pair[0];e=links[i];sd,td=order[i][:2]
            a,b=e['start'],e['end']
            left=loc[a][1]+offset(ports[a,sd],(i,0),h)
            right=loc[b][1]+offset(ports[b,td],(i,1),h)
            if not sd:left,right=right,left
            return (0,-left,-right) if left<=right else (1,right,left)
        if all(order[i][0]!=order[i][1] for i,_ in wires):wires.sort(key=rail)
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
            if g==0:
                yy=y-18-14*tracks[g].index(i)
            else:
                yy=y-row*dy+g*dy-(dy-h)+offset(tracks[g],i,dy-h)
            pts.extend([(xx,A[1]),(xx,yy),(uu,yy),(uu,B[1])])
        pts.append(B)
        need(math.dist(pts[-1],pts[-2])>=12,'Port clearance')
        e.update(points=pts,ports=[sd,sy/h,td,ty/h])
def paint(a,r,d):
    nodes,links,lanes,kinds=parse(a,r)
    w,h,gap,dy=218,90,108,196
    if not a.get('strict'):
        degree=Counter(e[f] for e in links for f in ('start','end'))
        def room(text):return math.ceil(16*sum(1 if east_asian_width(ch) in 'WFA' else .78 for ch in text))
        widest=max(max(room(n['label']),room(n['subtitle'])+(88 if n.get('number') else 0)) for n in nodes.values())
        w=max(w,widest+24,max(room(g['label'])+38 for g in lanes))
        if max(degree.values(),default=0)>5:h=max(h,20*(max(degree.values())+1))
        if len(links)>7:gap=max(gap,13*(len(links)+1))
        dy=h+max(106,gap-2)
        if (w,h,gap)!=(218,90,108):r['repairs'].append(['room for labels and connectors',w,h,gap])
    # Return paths between top-row nodes can avoid the forward fan-out by using a clear upper lane.
    first={lane['keys'][0]:i for i,lane in enumerate(lanes)}
    returns=sum(e['start'] in first and e['end'] in first and first[e['start']]-first[e['end']]>1 for e in links)
    top=163+14*returns;rows=max(len(g['keys']) for g in lanes)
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
    label('heading',36,47,('待核稿   /   ' if r['pending'] else '')+a['title'],29,W-72,INK,True)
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
            p.text('name-'+k,x+w/2,y+h/2+(-9 if sub else 7),rec['label'],22,w-20,INK,True,True)
            if sub:p.text('note-'+k,x+w/2,y+h/2+22,sub,17,w-18,INK,False,True)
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
    label('credit',36,H-26,credit(a,r)+('   ·   交叉处不连接' if r['crossings'] else ''),17,W-72,MUTED)
    root=p.export(d,r,render_dpi(a,r,W,H))
    ET.ElementTree(mx).write(d/'figure.drawio',encoding='utf-8',xml_declaration=True)
    svg={el.get('id'):el for el in root if el.get('id')}
    native={el.get('id'):el for el in ET.parse(d/'figure.drawio').iter('mxCell')}
    for key,node in nodes.items():
        need(svg['name-'+key].text==node['label'] and native[node['svg']].get('value').splitlines()[0]==node['label'],'Label drift '+key)
        if 'number' in node:need(svg[node['svg']].get('fill')==node['number']['color'],'Mismatched scale')
    for e in links:
        key=e['svg'];edge=native[key]
        need(edge.get('source')=='n-'+e['start'] and edge.get('target')=='n-'+e['end'],'draw.io endpoint mismatch')
        need((edge.get('data-out'),edge.get('data-in'),edge.get('data-kind'))==
             (e['from_port'],e['to_port'],e['kind']),'draw.io port or carrier drift')
        need(svg[key].get('points')==fmt(e['points']) and svg[key].get('stroke')==kinds[e['kind']][1],'Route mismatch')
        need(bool(svg[key].get('stroke-dasharray'))==e['proposed'],'Uncertainty changed')
        need((key+'-tip' in svg)==(kinds[e['kind']][2]!='none'),'Wrong endpoint mark')
    r['sha256']['figure.drawio']=digest(d/'figure.drawio')
    r['review'].append('draw.io uses native shapes. Fine line endings and typography can vary by editor.')
    checked={}
    for ref in [v['source'] for v in nodes.values()]+[e['source'] for e in links]+[n['number']['source'] for n in nodes.values() if 'number' in n]+[g['source'] for g in lanes if g['source']]:
        if ref['file'] not in checked:checked[ref['file']]=digest(ref['file'])
        need(checked[ref['file']]==ref['sha256'],'Source changed while drawing')
if __name__=='__main__':launch(paint)
