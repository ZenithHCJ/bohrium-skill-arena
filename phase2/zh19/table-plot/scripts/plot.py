"""Read original tabular records. No implicit aggregation, sorting or imputation."""
from ink import *
from decimal import Decimal,InvalidOperation
from collections import defaultdict
from itertools import pairwise
from io import StringIO
COLORS=[TEAL,BLUE,'#C86434','#865BA6','#A73761','#82712D']
def value(s):
    if s.strip().lower() in ('','-','na','n/a','null','缺测','未测','nan'):return None
    try:
        x=Decimal(s.replace('−','-').removesuffix('%'))
        need(x.is_finite() and math.isfinite(float(x)),'Non-finite data')
        return x
    except InvalidOperation:raise ValueError('Unsupported reading: '+s)
def table(j):
    a=j.a
    p=Path(a.data if hasattr(a,'data') else j.file)
    sid=j.register(p)
    src=read(p)
    need(src.strip(),'Empty table. Include a header and at least one reading.')
    sep='\t' if '\t' in src.splitlines()[0] else ','
    it=csv.reader(StringIO(src),delimiter=sep)
    cols=[s.strip() for s in next(it)]
    need(len(cols)==len(set(cols)) and all(cols),'Specify unique column names')
    x=a.x or cols[0]
    y=a.y or (cols[1] if len(cols)==2 else None)
    required=[x,y]+[s for s in (a.series,a.err,a.units) if s]
    need(set(required)<=set(cols) and len(required)==len(set(required)),'Choose distinct --x --y and optional --series columns from '+str(cols))
    rows=[];units=set();names=[];ticks=[];percent=set();segment=0
    for row in it:
        i=it.line_num
        if not row:continue
        if len(row)!=len(cols):j.flag(i,'Wrong field count');segment+=1;continue
        d=dict(zip(cols,map(str.strip,row)))
        label=d[x];key=d[a.series] if a.series else y
        if not label or not key:j.flag(i,'Missing category or series');segment+=1;continue
        invalid=False;err=None
        try:val=value(d[y])
        except ValueError as e:
            j.flag(i,e);val=None;invalid=True
        if val is not None:
            has_percent=d[y].endswith('%')
            if has_percent:units.add('%')
            declared=(d[a.units] if a.units else '') or a.unit
            if a.units and not d[a.units] and not a.unit:j.flag(i,'Check the blank unit for this reading')
            if declared:units.add(declared)
            percent.add(has_percent or declared=='%')
            if a.err:
                try:
                    e=value(d[a.err])
                    need(e is None or e>=0,'Negative uncertainty')
                    need(not d[a.err].endswith('%') or declared=='%' or has_percent,'Check unit of error value')
                    err=e
                except ValueError as ex:j.flag(i,'Omitted error bar, retained measurement. '+str(ex))
        if label not in ticks:ticks.append(label)
        if key not in names:names.append(key)
        rows.append(dict(x=label,key=key,val=val,err=err,raw=d[y],row=i,invalid=invalid,segment=segment))
    need(len(percent)<=1,'Mixed explicit percentages and unmarked values. Verify the scale, then use consistent units.')
    if a.unit:units.add(a.unit)
    need(len(units)<=1,'Separate mixed units or supply a conversion with evidence')
    unit=next(iter(units),'')
    need(any(r['val'] is not None for r in rows),'No numeric measurements')
    need(len(names)<=len(COLORS),'Split into panels with six or fewer groups')
    mode=a.kind
    numeric=False
    try:numeric=all(value(t) is not None for t in ticks)
    except ValueError:pass
    if mode=='auto':mode='dot' if numeric else 'bar'
    seen=set()
    for r in rows:
        sig=(r['x'],r['key'])
        if mode!='dot':need(sig not in seen,'Repeated x within group. Choose dot or a documented summary.')
        seen.add(sig)
    j.r['plot']={'x':x,'y':y,'series':names,'unit':unit,'kind':mode,'error_column':a.err,'source':sid}
    return rows,names,ticks,mode,unit,numeric

def chart(j,s,tab,l,t,w,h):
    rows,names,ticks,mode,unit,numeric=tab
    yname=j.r['plot']['y']
    label=(j.a.measure or yname)+(' ('+unit+')' if unit else '')
    s.text(l,t-36,label,fit(label,15,w*.34),INK,bold=True)
    if len(names)>1:
        step=(w*.63)/len(names)
        for idx,name in enumerate(names):
            x=l+w*.37+idx*step
            s.dot(x,t-41,4,COLORS[idx]);s.text(x+11,t-36,name,fit(name,14,step-16,8))
    ys=[float(r['val']+m*(r['err'] or 0)) for r in rows if r['val']!=None for m in (-1,1)]
    low=min(ys);high=max(ys)
    if mode=='bar':low=min(0,low);high=max(0,high)
    span=high-low or max(abs(high)*.2,1)
    if low==high or mode!='bar' or low<0:low-=span*.18
    high+=span*.18
    ideal=(high-low)/5
    base=10**math.floor(math.log10(ideal))
    interval=next(z*base for z in (1,2,2.5,4,5,10) if z*base>=ideal)
    low=math.floor(low/interval)*interval
    high=math.ceil(high/interval)*interval
    ycoord=lambda y:t+h*(high-y)/(high-low)
    for i in range(round((high-low)/interval)+1):
        q=low+interval*i
        if abs(q)<interval*1e-7:q=0
        yy=ycoord(q)
        s.poly([(l,yy),(l+w,yy)],RULE,.7)
        labeltick=f'{q:.5g}'
        s.text(l-10,yy+4,labeltick,fit(labeltick,12,56,8),GRAY,'right')
    if low<=0<=high:s.poly([(l,ycoord(0)),(l+w,ycoord(0))],GRAY,1)
    gap=w/len(ticks)
    if numeric and mode!='bar':
        xx=list(map(lambda z:float(value(z)),ticks));mn=min(xx);mx=max(xx)
        xc=lambda k:l+w*.5 if mn==mx else l+w*(.04+.92*(float(value(k))-mn)/(mx-mn))
    else:xc=lambda k:l+(ticks.index(k)+.5)*gap
    last=-1e5
    for key in sorted(ticks,key=xc):
        x=xc(key);pt=fit(key,13,max(48,gap-7),9);wd=length(key,pt)
        if x-wd/2<last+6:
            j.r.setdefault('skipped_tick_labels',[]).append(key);continue
        s.text(x,t+h+24,key,pt,GRAY,'center');last=x+wd/2
    s.text(l+w/2,t+h+52,j.r['plot']['x'],14,INK,'center',True)
    prev={};segment=0;step=gap*.78/len(names)
    for r in rows:
        if r['segment']!=segment:
            prev.clear();segment=r['segment']
        idx=names.index(r['key']);color=COLORS[idx]
        x=xc(r['x'])+(idx-(len(names)-1)/2)*step if mode=='bar' else xc(r['x'])
        ref='row-'+str(r['row']);s.group(ref)
        j.record(ref,**{k:str(v) if isinstance(v,Decimal) else v for k,v in r.items()},color=color,source=j.r['plot']['source'])
        if r['val'] is None:
            prev.pop(r['key'],None)
            s.text(x,t+h-6,'待核' if r['invalid'] else 'NA',11,GRAY,'center')
            continue
        y=float(r['val']);p=ycoord(y)
        if mode=='bar':
            zero=ycoord(0);bw=min(76,.78*step)
            if y:s.box(x-bw/2,min(zero,p),bw,abs(zero-p),color)
            else:s.poly([(x-bw/2,p),(x+bw/2,p)],color,2)
        else:
            if mode=='line' and r['key'] in prev:s.poly([prev[r['key']],(x,p)],color,2)
            prev[r['key']]=(x,p);s.dot(x,p,4,color)
        delta=float(r['err'] or 0)
        if delta:
            for yy in [ycoord(y+delta),ycoord(y-delta)]:s.poly([(x-5,yy),(x+5,yy)],INK,1.2)
            s.poly([(x,ycoord(y+delta)),(x,ycoord(y-delta))],INK,1.2)
        if mode=='bar' or j.a.labels:
            tag=r['raw']+('%' if unit=='%' and not r['raw'].endswith('%') else '')
            s.text(x,ycoord(y+delta)-8 if y>=0 or mode!='bar' else ycoord(y-delta)+15,tag,fit(tag,14,step*.9,8),INK,'center',True)
    if any(r['val'] is None and not r['invalid'] for r in rows):s.text(l,t+h+52,'NA  缺测',11,GRAY)

def difference(j,tab,args,within=False):
    rows,names,ticks,mode,unit,numeric=tab
    key,first,second=args
    selected=[]
    need(first!=second,'Choose two distinct groups')
    for name in (first,second):
        u,v=(name,key) if within else (key,name)
        vals=[r for r in rows if r['x']==u and r['key']==v]
        if len(vals)!=1 or vals[0]['val'] is None:
            j.flag(key,'Difference needs exactly two measured values');return ''
        selected+=vals
    lhs,rhs=selected
    val=lhs['val']-rhs['val'];u='个百分点' if unit=='%' else unit
    label=f'{key}    {first} − {second}    {val} {u}'
    j.record('difference',source=j.r['plot']['source'],rows=[r['row'] for r in selected],formula='first minus second',unit=u,value=str(val))
    return label

def render(j,kind):
    a=j.a;tab=table(j)
    if a.palette:
        palette=a.palette.split(',')
        need(len(palette)>=len(tab[1]) and all(re.fullmatch('#[0-9A-Fa-f]{6}',c) for c in palette),'One #RRGGBB color per series')
        COLORS[:len(palette)]=palette
        j.r['changes'].append(['palette',palette])
    gap=max(100,len(tab[1])*92) if tab[3]=='bar' else 26
    w=max(830,len(tab[2])*gap+152)
    need(w<9500,'Split dense measurements into panels')
    diff=[difference(j,tab,args,mode) for mode,group in [(False,a.difference),(True,a.within)] for args in group]
    diff=[d for d in diff if d]
    extra=28*max(0,len(diff)-1)
    if kind==5:
        src=read(j.file).splitlines()
        notes=[]
        for tag,num in zip(['研究问题','方法','主要发现','适用范围'],a.lines):
            need(1<=num<=len(src) and src[num-1].strip(),'Select a non-empty source line for '+tag)
            txt=src[num-1].strip()
            j.record(tag,source=1,line=num,quote=txt)
            notes.append((tag,txt))
        w=max(w+300,1100);rail=306
        pts=[18,15,16,14]
        heights=[48+len(lines(t,n,rail-48))*n*1.45 for (tag,t),n in zip(notes,pts)]
        h=max(612,math.ceil(sum(heights)+132))+extra
        s=Ink(w,h)
        s.box(22,84,rail,h-112,PALE)
        off=114
        for idx,((tag,txt),pt,dh) in enumerate(zip(notes,pts,heights)):
            s.group('note-'+str(idx+1));s.text(45,off,f'0{idx+1}    {tag}',13,TEAL,bold=True)
            s.block(45,off+25,txt,rail-48,pt);off+=dh
        l=rail+104
    else:
        h=562+extra;l=88;s=Ink(w,h)
    s.group('heading')
    title=a.title or j.r['plot']['y']
    s.box(24,21,5,30,TEAL);s.text(42,45,title,fit(title,23,w-86),INK,bold=True)
    for i,d in enumerate(diff):s.text(l,h-42-extra+28*i,d,fit(d,19,w-l-52),TEAL,bold=True)
    chart(j,s,tab,l,147,w-l-54,h-extra-(284 if diff else 250))
    if kind==5:j.r['review'].append('Cross-check source statements and the plotted comparison. Confirm the scope of the conclusion.')
    s.export(j)
def main(kind):
    p=parser('Plot source rows' if kind==2 else 'Compose an evidence panel')
    for n in ['x','y','series','unit','units','err','measure']:p.add_argument('--'+n)
    p.add_argument('--within',nargs=3,action='append',default=[],metavar=('SERIES','FIRST_X','SECOND_X'))
    p.add_argument('--difference',nargs=3,action='append',default=[],metavar=('CATEGORY','FIRST','SECOND'))
    p.add_argument('--palette',help='Comma-separated #RRGGBB colors, in first-seen group order')
    p.add_argument('--labels',action='store_true')
    p.add_argument('--kind',choices=['auto','bar','line','dot'],default='auto')
    p.add_argument('--dpi',type=int,default=200)
    if kind==5:
        p.add_argument('--data',required=True,type=Path)
        p.add_argument('--lines',type=int,nargs=4,required=True)
    run(p,lambda j:render(j,kind))
