"""Single-sheet editable graphical abstract. Each metric and condition owns its scale."""
import csv
from decimal import Decimal,InvalidOperation
from collections import OrderedDict
from plate import *

def data(file,a,r):
    groups=OrderedDict();strict=a.get('strict')
    fields=['指标','条件','组别','数值','单位','出处']
    alias=dict(zip(('metric','condition','group','value','unit','source'),fields))
    with Path(file).open(encoding='utf-8-sig',newline='') as fp:
        header=fp.readline();fp.seek(0)
        default='\t' if file.lower().endswith('.tsv') else ','
        choices=[]
        for sep in [default] if strict else (',','\t',';'):
            keys=next(csv.reader([header],delimiter=sep))
            norm=keys if strict else [alias.get(x.strip().lower(),x.strip()) for x in keys]
            if len(norm)==len(fields) and set(norm)==set(fields):choices.append((sep,keys,norm))
        need(len(choices)==1,'Identify columns for '+','.join(fields))
        sep,keys,norm=choices[0]
        if sep!=default or keys!=norm:r['repairs'].append(['read header',sep,keys,norm])
        rows=csv.reader(fp,delimiter=sep,strict=True);next(rows)
        for row in rows:
            line=rows.line_num
            if not row:continue
            if len(row)!=len(fields) or not all(v.strip() for v in row):
                issue(a,r,'row '+str(line),'Missing or extra fields',row);continue
            cells=dict(zip(norm,row))
            metric,condition,name,raw,unit,ref=[cells[k].strip() for k in fields]
            try:
                value=None if raw=='NA' else Decimal(raw.replace('−','-'))
                need(value is None or value.is_finite(),'Non-finite value')
                need(value is None or bool(re.fullmatch(r'[+−-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?',raw)),'Check number format')
            except (InvalidOperation,ValueError):
                issue(a,r,'row '+str(line),'Check measurement against original',row);continue
            key=(metric,condition,unit)
            panel=groups.setdefault(key,[])
            panel.append(dict(label=name,raw=raw,source=ref,line=line,mark='row'+str(line),missing=value is None))
    need(groups,'No verifiable data rows')
    from collections import Counter
    for panel in groups.values():
        counts=Counter(x['label'] for x in panel)
        for row in panel:
            if counts[row['label']]>1:
                need(not strict,'Identify repeated labels')
                row['original_label']=row['label']
                row['label']+=' · L'+str(row['line'])
                r['repairs'].append(['kept separately',row['original_label'],row['line']])
        need(len(set(x['label'] for x in panel))==len(panel),'Choose distinct group labels')
    return groups
def comparison(text,x,y):
    """Parse a single affirmative pair, without guessing causal or negative claims."""
    key=lambda label: r'(?<![A-Za-z0-9_])'+re.escape(label)+r'(?![A-Za-z0-9_])'
    if x in y or y in x:return
    left,right=list(re.finditer(key(x),text)),list(re.finditer(key(y),text))
    if len(left)!=1 or len(right)!=1:return
    a,b=left[0],right[0]
    if a.start()>b.start() or re.search(r'不|未|无|并非|是否|[?？]|\b(?:not|no)\b',text,re.I):return
    gap=text[a.end():b.start()].strip()
    rest=re.split(r'[,，;；]',text[b.end():],maxsplit=1)[0].strip()
    if any(z in gap for z in ('≥','≤','>=','<=','!=','约等','近似')):return
    if re.search(r'[高大长多快强]于|高过|>|(?:greater|higher|larger) than',gap,re.I):return '>'
    if re.search(r'[低小短少慢弱]于|低过|<|(?:less|lower|smaller) than',gap,re.I):return '<'
    if gap in ('=','==','等于','equals'):return '='
    if re.fullmatch(r'(?:的[^，,。比]{1,12})?(?:要|相)?比',gap):
        tail=re.search(r'(?:更|较|显著|明显|要)?([高大长多快强低小短少慢弱])(?:了|出|[.。！!]|[0-9\s]|$)',rest)
        if tail:return '>' if tail[1] in '高大长多快强' else '<'


def scope_panels(groups,clause):
    """Use full tokens for numeric conditions, including scaled metric units."""
    import unicodedata
    norm=lambda x:unicodedata.normalize('NFKC',x).replace('−','-')
    clause=norm(clause)
    def mentioned(text):
        pat=r'\s*'.join(re.escape(x) for x in norm(text).split())
        return re.search(r'(?<![0-9A-Za-z_.])'+pat+r'(?![0-9A-Za-z_])',clause)
    panels=list(groups.items())
    number=r'[-+]?(?:\d+(?:\.\d+)?|\.\d+)'
    for field in (0,1,2):
        choices={key[field] for key,_ in panels if mentioned(key[field])}
        if field==1:
            conditions={}
            for key,_ in panels:
                m=re.fullmatch('('+number+r')\s*([A-Za-z%°μΩ/]+)',norm(key[1]))
                if m:conditions.setdefault(m[2],{}).setdefault(Decimal(m[1]),set()).add(key[1])
            for unit,mapping in conditions.items():
                pattern=r'(?<![0-9A-Za-z_.+-])('+number+r')\s*'+re.escape(unit)+r'(?![0-9A-Za-z_])'
                stated={Decimal(v) for v in re.findall(pattern,clause)}
                if stated-mapping.keys():return []
                if stated:
                    choices.update(condition for v in stated for condition in mapping[v])
        if choices:panels=[p for p in panels if p[0][field] in choices]
    return panels

def compare_amount(clause,sign,v,w,unit):
    """Only check unambiguous percentage-point or relative changes with a known denominator."""
    if unit not in ('%','％'):return None
    m=re.search(r'(?:高于|低于|高|低|增加|减少|上升|下降|多|少)(?:了|出)?\s*(\d+(?:\.\d+)?)\s*(个百分点|[%％])',clause)
    if not m:return None
    displayed=Decimal(m[1])
    if m[2]=='个百分点':expected=abs(v-w)
    elif w>0:expected=abs(v-w)/w*100
    else:return 'A relative difference needs a positive reference value'
    if abs(displayed-expected)>Decimal('0.5').scaleb(displayed.as_tuple().exponent):
        return 'Check change, denominator and percentage points'
    return None

def literal_pair(clause,metric,row):
    if 'original_label' in row:return None
    token=r'(?<![a-zA-Z0-9_])'+re.escape(row['label'])+r'(?![a-zA-Z0-9_])'
    pat=token+r'\s*(?:的?\s*'+re.escape(metric)+r')?\s*(?:为|是|=|:|：|was\b|is\b)\s*([+−-]?\d+(?:\.\d+)?)\s*[%％]'
    m=re.search(pat,clause)
    if m and (row['missing'] or Decimal(m[1].replace('−','-'))!=Decimal(row['raw'].replace('−','-'))):
        return dict(line=row['line'],group=row['label'],reported=m[1],reason='Check group value against its original row')

def check_claims(groups,a,r):
    if not groups:return
    labels={row.get('original_label',row['label']) for rows in groups.values() for row in rows}
    for tag in ('title','result'):
        statement=r['claims'][tag]['text']
        issues=[]
        for clause in re.split(r'[；;。!！\n]',statement):
            names=sorted((x for x in labels if x in clause),key=clause.index)
            applicable=scope_panels(groups,clause)
            if len(applicable)==1:
                (metric,cond,unit),entries=applicable[0]
                if unit in ('%','％'):
                    for row in entries:
                        conflict=literal_pair(clause,metric,row)
                        if conflict:issues.append(conflict)
            if len(names)!=2:continue
            x,y=names
            sign=comparison(clause,x,y)
            if not sign:continue
            panels=scope_panels(groups,clause)
            if not panels:
                issues.append(dict(reason='No matching measurement condition',pair=[x,y]))
                continue
            if len(panels)>1 and not re.search(r'均|皆|都|每组|各组|\bevery\b|\ball\b',clause,re.I):
                issues.append(dict(reason='Specify metric, condition and unit',pair=[x,y]))
                continue
            for (metric,condition,unit),rows in panels:
                pair=[[z for z in rows if z.get('original_label',z['label'])==name] for name in (x,y)]
                proof=dict(metric=metric,condition=condition,unit=unit,comparison=[x,sign,y],
                           lines=[z['line'] for group in pair for z in group])
                if any(len(group)!=1 or group[0]['missing'] for group in pair):
                    issues.append(dict(proof,reason='No unique comparable pair'));continue
                v,w=[Decimal(g[0]['raw'].replace('−','-')) for g in pair]
                if not {'>':v>w,'<':v<w,'=':v==w}[sign]:
                    issues.append(dict(proof,values=[str(v),str(w)],reason='Direction conflicts with data'))
                else:
                    difference=compare_amount(clause,sign,v,w,unit)
                    if difference:issues.append(dict(proof,reason=difference))
                    else:r.setdefault('checked_comparisons',[]).append(proof)
        if issues:
            issue(a,r,tag,'Check comparison against source rows',dict(claim=statement,conflicts=issues))
            r['claims'][tag]['text']='比较结论待核对，请参照图中原始读数。'
def draw(a,r,d):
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
    groups=data(a['table'],a,r) if a.get('table') else {}
    need(bool(groups)!=bool(a.get('observations')),'Use one evidence type: table or qualitative observations')
    if groups:r['sources'][a['table']]=digest(a['table'])
    check_claims(groups,a,r)
    title=r['claims']['title']['text'];result=r['claims']['result']['text']
    if r['pending']:
        r['claims']['title']['text']=title='待核稿    /    '+title
    domains={}
    for (metric,cond,unit),rows in groups.items():
        values=[Decimal(x['raw'].replace('−','-')) for x in rows if not x['missing']]
        lo,hi=domains.get((metric,unit),(Decimal(0),Decimal(0)))
        domains[metric,unit]=(min([lo,*values]),max([hi,*values]))
    n=len(groups);W=1440;cols=1 if n<=1 else 2
    slot=(W-96-32*(cols-1))/cols
    h=118+max((len(v) for v in groups.values()),default=3)*47
    H=356+max(1,math.ceil(n/2))*h+156
    p=Plate(W,H)
    p.box(0,0,12,H,RED if r['pending'] else TEAL)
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
        if not vals:r['review'].append('No observed values for '+metric+'. All rows are marked NA.')
        lo,hi=domains[metric,unit]
        span=hi-lo or Decimal(1)
        from unicodedata import east_asian_width
        margin=max(170,max(32+16*sum(1 if east_asian_width(ch) in 'WFA' else .77 for ch in t['label']) for t in rows))
        need(slot-margin-186>=90,'Split long labels or enlarge the figure')
        X=x+margin;L=slot-margin-186
        zero=X+float(-lo/span)*L
        p.box(zero,y+82,1.6,47*len(rows),'#6F8999',name+'-axis')
        for j,(row,v) in enumerate(pairs):
            cy=y+108+j*47;k=row['mark']
            p.text(k+'-label',x+18,cy+5,row['label'],19,margin-29)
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
    if groups:p.text('scale',52,H-68,'同指标同单位共用量程，竖线为零。正值向右，负值向左。NA 表示缺测。',17,1330,MUTED)
    p.text('credit',52,H-30,credit(a,r),17,1330,RED if r['pending'] else MUTED)
    root=p.export(d,r,render_dpi(a,r,W,H))
    svg={el.get('id'):el for el in root if el.get('id')}
    for k,b in r['claims'].items():need(svg[k].text==('适用边界    ' if k=='limit' else '')+b['text'],'Changed story '+k)
    if groups:
        need(digest(a['table'])==r['sources'][a['table']],'Table changed during rendering')
        for idx,(fields,original) in enumerate(data(a['table'],a,dict(repairs=[],pending=[])).items()):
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
if __name__=='__main__':launch(draw)
