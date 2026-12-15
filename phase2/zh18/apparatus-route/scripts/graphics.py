"""Editable compact instrument and evidence figures, no rasterized text."""
import re,math,json,unicodedata,xml.etree.ElementTree as ET
from pathlib import Path
import pymupdf as pdf
ink='#122E48';teal='#006B65';amber='#AF491B';blue='#3859A3'
def need(v,msg):
    if not v:raise ValueError(msg)
def width(s):
    return sum(1.02 if unicodedata.east_asian_width(c) in 'WF' else .65 for c in s)
def draw(a,out,mode):
    fixes=[]
    def item(tag,**kw):return ET.SubElement(root,tag,{k.replace('_','-'):str(v) for k,v in kw.items()})
    def box(x,y,w,h,c):
        return item('rect',x=x,y=y,width=w,height=h,fill=c)
    def text(k,x,y,t,n,w,c=ink,b=False):
        t=str(t).strip()
        need(t and '\n' not in t,k+' empty or multiline')
        sz=min(n,int(w/max(width(t),1)))
        need(sz>=16,'shorten '+k+' '+t)
        if sz<n:fixes.append([k,n,sz])
        item('text',id=k,x=x,y=y,font_size=sz,font_family='sans-serif',fill=c,font_weight='700' if b else '400').text=t
    W=1440;H=810
    root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(W),height=str(H),viewBox=f'0 0 {W} {H}')
    box(0,0,W,H,'white')
    text('title',48,68,a['title'],39,1340,ink,True)
    box(48,94,1344,4,teal)
    if mode=='apparatus':
        need(a['edges'] and a['source'].strip(),'need reviewed edges and source')
        nodes=a['nodes'];m=len(nodes);cols=(m+1)//2
        need(4<=m<=10,'4–10 nodes')
        kinds=a['legend']; need(1<=len(kinds)<=3,'1–3 carriers')
        colors=[teal,amber,blue]
        for i,label in enumerate(kinds):
            x=54+440*i
            box(x,140,44,6,colors[i])
            text('legend'+str(i),x+56,150,label,22,368,colors[i])
        gap=60;w=(1344-gap*(cols-1))/cols
        pos=[]
        for i,s in enumerate(nodes):
            slot=a['order'].index(i+1) if 'order' in a else i
            x=48+(slot if slot<cols else 2*cols-slot-1)*(w+gap)
            y=195 if slot<cols else 480
            pos.append((x,y))
            name,_,note=s.partition('/')
            box(x,y,w,125,'#EDF4F7').set('id','node'+str(i+1));box(x,y,w,5,ink)
            text('name'+str(i+1),x+12,y+53,name,26,w-24,ink,True)
            if note:text('port'+str(i+1),x+12,y+97,note,21,w-24)
        edges=a['edges']
        need(len(edges)==len(set(tuple(e[:2]) for e in edges)),'duplicate edge')
        ports={};lanes=[]
        for idx,(i,j,k) in enumerate(edges):
            need(1<=i<=m and 1<=j<=m and i!=j and 1<=k<=len(kinds),'bad edge')
            x,y=pos[i-1];u,v=pos[j-1]
            if y==v and abs(abs(x-u)-(w+gap))<.01 and not (i>j and any(pair[:2]==[j,i] for pair in edges)):continue
            lanes.append(idx)
            for z in [i,j]:ports.setdefault(z,[]).append(idx)
        need(len(lanes)<=9 and all(len(group)<=6 for group in ports.values()),'too many side links')
        def port(i,k):
            x,y=pos[i-1];lst=ports[i]
            # Offset opposing banks to keep distinct channel trunks apart.
            fraction=(lst.index(k)+1)/(len(lst)+1)
            return (round(x+w*fraction+(5 if y==480 else -5),2),320 if y==195 else 480)
        for idx,(i,j,k) in enumerate(edges):
            x,y=pos[i-1];u,v=pos[j-1]
            if idx not in lanes:
                pts=[(x+w if x<u else x,y+62),(u if x<u else u+w,v+62)]
            else:
                (X,Y),(U,V)=port(i,idx),port(j,idx)
                mid=340+120*(lanes.index(idx)+1)/(len(lanes)+1)
                pts=[(X,Y),(X,mid),(U,mid),(U,V)] if X!=U else [(X,Y),(U,V)]
            end=pts[-1];p=pts[-2];dx=end[0]-p[0];dy=end[1]-p[1]
            length=math.hypot(dx,dy)
            need(length>=15,'ambiguous or short edge')
            dx/=length;dy/=length
            arrow=[end]+[(end[0]-14*dx+s*7*dy,end[1]-14*dy-s*7*dx) for s in (-1,1)]
            fmt=lambda pts:' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
            item('polyline',id=f'e{i}-{j}',points=fmt(pts),stroke=colors[k-1],stroke_width=4,fill='none')
            item('polygon',id=f'e{i}-{j}-tip',points=fmt(arrow),fill=colors[k-1])
        box(48,652,1344,72,ink)
        text('route',70,699,a['route'],25,1300,'white',True)
    else:
        for i,(label,k) in enumerate([('研究问题','question'),('方法','method'),('适用范围','limit')]):
            y=158+i*190
            text(k+'-head',48,y,label,21,270,teal if i<2 else amber,True)
            t=a[k];need('\n' not in t and t.strip(),'supply one paragraph for '+k);lines=['']
            for token in re.findall(r'[a-zA-Z0-9±.µ%-]+|.',t):
                if width(lines[-1]+token)>23 and token not in '，。、；）':lines.append(token)
                else:lines[-1]+=token
            need(len(lines)<=4,'shorten '+k)
            for j,l in enumerate(lines):text(k+str(j),48,y+44+j*34,l,24,566)
        box(658,132,734,135,ink)
        text('result',685,188,a['result'],33,680,'white',True)
        text('condition',685,233,a['condition'],22,680,'#D2F3ED')
        names=a['values'];unit=a['unit']
        need(len({str(v[0]).strip() for v in names})==len(names),'labels must distinguish groups')
        vals=[float(x[1]) for x in names];need(1<=len(vals)<=4 and all(map(math.isfinite,vals)) and unit.strip(),'bad measurements')
        lo=min(0,*vals);hi=max(0,*vals)
        scale=lambda v:889+328*(v-lo)/(hi-lo or 1)
        text('unit',680,326,unit,24,690,ink,True)
        text('zero',scale(0)-6,364,'0',17,50)
        box(scale(0),373,2,285,'#8AA4AF').set('id','baseline')
        for i,(name,raw) in enumerate(names):
            y=410+int(i*276/len(vals))
            text('label'+str(i),680,y,name,22,195)
            v=vals[i]
            box(min(scale(0),scale(v)),y-24,abs(scale(v)-scale(0)),25,teal if v>=0 else amber).set('id','bar'+str(i))
            text('value'+str(i),1236,y,raw,23,153,ink,True)
        text('note',680,707,a.get('note','同一指标共用零基线，条长表示数值大小。'),19,700)
    text('source',48,778,a['source'],19,1340)
    svg=out/'figure.svg'
    ET.ElementTree(root).write(svg,encoding='utf-8')
    if mode=='apparatus':
        from wirecheck import scan
        report=scan(svg)
        need(not report['warnings'],str(report))
    with pdf.open(svg) as d:(out/'figure.pdf').write_bytes(d.convert_to_pdf())
    with pdf.open(out/'figure.pdf') as d:
        d[0].get_pixmap(matrix=pdf.Matrix(1.5,1.5)).save(out/'figure.png')
        need('\ufffd' not in d[0].get_text(),'missing glyph')
    return fixes
