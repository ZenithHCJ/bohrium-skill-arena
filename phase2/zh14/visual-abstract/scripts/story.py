"""Single-sheet editable graphical abstract. Each metric and condition owns its scale."""
import csv
from decimal import Decimal
from collections import OrderedDict
from plate import *

def data(file):
    groups=OrderedDict()
    with Path(file).open(encoding='utf-8-sig',newline='') as fp:
        it=csv.DictReader(fp,delimiter='\t' if file.lower().endswith('.tsv') else ',')
        fields=it.fieldnames
        required=['指标','条件','组别','数值','单位','出处']
        need(fields and set(required)==set(fields) and len(fields)==len(required),'Use exactly '+','.join(required))
        for row in it:
            line=it.line_num
            need(None not in row and all((row[k] or '').strip() for k in required),'Missing or extra cell in row '+str(line)+'; use NA for documented missing data')
            metric,condition,name,raw,unit,ref=[row[k].strip() for k in required]
            value=None if raw=='NA' else Decimal(raw.replace('−','-'))
            need(value is None or value.is_finite(),'Non-finite measurement')
            key=(metric,condition,unit)
            panel=groups.setdefault(key,[])
            need(not any(x['label']==name for x in panel),'Duplicate group under same conditions; identify replicates separately')
            panel.append(dict(label=name,raw=raw,source=ref,line=line,mark='row'+str(line),missing=value is None))
    need(1<=len(groups)<=4,'Up to four metric/condition/unit panels per sheet')
    need(all(1<=len(v)<=6 for v in groups.values()),'Split groups into smaller panels')
    return groups
def draw(a,d,r):
    src=Path(a['source'])
    lines=src.read_text(encoding='utf-8-sig').splitlines()
    r.update(sources={src.name:digest(src)},claims={},panels=[])
    def claim(k,pair):
        s,n=pair
        need(isinstance(s,str) and s.strip() and type(n)==int and 1<=n<=len(lines) and lines[n-1].strip(),'Missing source line for '+k)
        r['claims'][k]=dict(text=s,line=n,excerpt=lines[n-1].strip())
        return s
    title=claim('title',a['title'])
    question=claim('question',a['question'])
    steps=[claim(f'step{i}',x) for i,x in enumerate(a['steps'])]
    need(2<=len(steps)<=5,'Use two to five method steps')
    result=claim('result',a['result']);limit=claim('limit',a['limit'])
    groups=data(a['table']) if a.get('table') else {}
    need(bool(groups)!=bool(a.get('observations')),'Use one evidence type: table or qualitative observations')
    if groups:r['sources'][a['table']]=digest(a['table'])
    n=len(groups);W=1440;cols=1 if n<=1 else 2
    slot=(W-96-32*(cols-1))/cols
    h=118+max((len(v) for v in groups.values()),default=3)*47
    H=356+max(1,math.ceil(n/2))*h+156
    p=Plate(W,H)
    p.box(0,0,12,H,TEAL)
    p.text('title',50,63,title,37,1340,INK,True)
    p.text('question',52,111,question,23,1334,MUTED)
    p.box(50,134,1340,2,'#CFDAE1')
    p.text('method',50,174,'研究路径',19,230,TEAL,True)
    stride=1348/len(steps)
    for i,s in enumerate(steps):
        x=52+i*stride
        p.box(x,192,41,41,TEAL)
        p.text('seq'+str(i),x+20,220,str(i+1),20,34,WHITE,True,True)
        p.text('step'+str(i),x+52,220,s,22,stride-107,INK,True)
        if i<len(steps)-1:
            stop=x+stride-18
            p.path([(stop-28,213),(stop,213)],MUTED,2)
            p.path([(stop-7,207),(stop,213),(stop-7,219)],MUTED,2)
    p.box(50,265,1340,66,INK)
    p.text('result',74,307,result,28,1294,WHITE,True)
    for i,((metric,cond,unit),rows) in enumerate(groups.items()):
        x=50+(i%cols)*(slot+32);y=352+(i//cols)*h
        name=f'panel{i}'
        p.box(x,y,slot-4,h-20,'#F1F6F8',name)
        p.text(name+'-unit',x+18,y+34,metric+'  ('+unit+')',22,slot-46,INK,True)
        p.text(name+'-condition',x+18,y+66,cond,17,slot-46,MUTED)
        pairs=[(row,None if row['missing'] else Decimal(row['raw'].replace('−','-'))) for row in rows]
        vals=[v for _,v in pairs if v is not None]
        need(vals,'No measured value in '+metric)
        lo=min(Decimal(0),*vals);hi=max(Decimal(0),*vals)
        span=hi-lo or Decimal(1)
        X=x+170;L=slot-356
        zero=X+float(-lo/span)*L
        p.box(zero,y+82,1.6,47*len(rows),'#6F8999',name+'-axis')
        for j,(row,v) in enumerate(pairs):
            cy=y+108+j*47;k=row['mark']
            p.text(k+'-label',x+18,cy+5,row['label'],19,141)
            p.text(k+'-value',x+slot-158,cy+5,row['raw'],19,137,INK,True)
            if v is None:
                p.text(k+'-gap',X+5,cy+5,'缺测',16,L-15,MUTED)
            else:
                end=zero+float(v/span)*L
                if v==0:p.path([(zero,cy-10),(zero,cy+10)],INK,4,k)
                else:p.box(min(end,zero),cy-10,abs(end-zero),18,TEAL if v>0 else RED,k)
        r['panels'].append(dict(metric=metric,condition=cond,unit=unit,domain=[str(lo),str(hi)],width=L,rows=rows))
    if not groups:
        obs=a['observations']
        need(1<=len(obs)<=3,'One to three independent observations')
        for i,pair in enumerate(obs):
            key='observation'+str(i);t=claim(key,pair)
            p.box(50,364+i*70,6,44,BLUE)
            p.text(key,80,395+i*70,t,24,1300,INK)
    p.text('limit',52,H-110,'适用边界    '+limit,21,1335,RED,True)
    if groups:p.text('scale',52,H-68,'各面板独立定标，竖线为零。正值向右，负值向左。NA 表示缺测。',17,1330,MUTED)
    p.text('credit',52,H-30,a.get('credit',str(src.name)),17,1330,MUTED)
    root=p.export(d,r,a.get('dpi',144))
    svg={el.get('id'):el for el in root if el.get('id')}
    for k,b in r['claims'].items():need(svg[k].text==('适用边界    ' if k=='limit' else '')+b['text'],'Changed story '+k)
    if groups:
        need(digest(a['table'])==r['sources'][a['table']],'Table changed during rendering')
        for idx,(fields,original) in enumerate(data(a['table']).items()):
            panel=r['panels'][idx]
            need(panel['rows']==original and tuple(panel[f] for f in ('metric','condition','unit'))==fields,'Data changed')
            axis=float(svg[f'panel{idx}-axis'].get('x'))
            lo,hi=map(Decimal,panel['domain'])
            for row in original:
                key=row['mark']
                need(svg[key+'-value'].text==row['raw'] and svg[key+'-label'].text==row['label'],'Check original row '+key)
                if row['missing']:
                    need(key not in svg,'Missing rendered as zero');continue
                v=Decimal(row['raw'].replace('−','-'));bar=svg[key]
                if not v:need(float(bar.get('points').split(',')[0])==round(axis,3),'Zero marker moved');continue
                expected=float(v/(hi-lo))*panel['width']
                need(abs(float(bar.get('x'))-axis-min(0,expected))<.001 and abs(float(bar.get('width'))-abs(expected))<.001,'Reversed or mis-scaled '+key)
                need(bar.get('fill')==(TEAL if v>0 else RED),'Direction color mismatch')
    need(digest(src)==r['sources'][src.name],'Source changed while drawing')
    save(d/'provenance.json',r)
if __name__=='__main__':
    plan,dest,report=job()
    draw(plan,dest,report)

