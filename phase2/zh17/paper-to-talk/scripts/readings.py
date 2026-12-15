"""Separate literal citation hits from numeric evidence on the actual PDF page."""
import re, unicodedata
from decimal import Decimal

def clean(s):
    return unicodedata.normalize('NFKC',str(s)).replace('−','-').strip()

NUM=r'[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[Ee][+-]?\d+)?'
def parse_number(s):
    m=re.fullmatch('('+NUM+r')\s*([%‰°µμ/°A-Za-z\d²³·^-]*)',clean(s))
    return (Decimal(m[1]),m[2]) if m else (None,'')

def points(options):
    """Yield row name, optional series, metric-column index and literal."""
    if options.get('chart'):
        c=options['chart']
        for j,(name,values) in enumerate(c['series'].items()):
            for label,value in zip(c['labels'],values):
                yield str(label),str(name),j,value
    elif options.get('table'):
        for row in options['table'][1:]:
            for j,value in enumerate(row[1:]):
                yield str(row[0]),'',j,value

def lines(page):
    result=[]
    words=sorted(page.get_text('words'),key=lambda w:(w[1]+w[3],w[0]))
    for word in words:
        x,y=(word[0]+word[2])/2,(word[1]+word[3])/2
        t=clean(word[4])
        if not result or abs(y-result[-1]['y'])>max(1.5,(word[3]-word[1])*.27):
            result.append(dict(y=y,words=[]))
        result[-1]['words'].append((x,t,list(word[:4])))
    for line in result:
        words=sorted(line['words'])
        line['text']=' '.join(w[1] for w in words)
        line['numbers']=[]
        for j,(x,t,box) in enumerate(words):
            if j and words[j-1][1] in ('-','+') and box[0]-words[j-1][2][2]<3:
                t=words[j-1][1]+t
            value,unit=parse_number(t.rstrip(';,，。'))
            if value is not None:line['numbers'].append((x,value,unit,box))
    return result

def contains(s,label):
    return bool(label and re.search(r'(?<![A-Za-z0-9_])'+re.escape(clean(label))+r'(?![A-Za-z0-9_])',s,re.I))

def table_scope(rows,quote,columns):
    """Disambiguate stacked tables by their local caption or repeated column headers."""
    compact=lambda s: ''.join(clean(s).split()).casefold()
    anchors=[i for i,r in enumerate(rows) if compact(quote) in compact(r['text'])]
    captions=[i for i,r in enumerate(rows) if re.match(r'^(?:table|表)\s*[A-Z]?(?:\d+|[IVX]+)\b\s*(?:[.:：．、–—]|$)',r['text'],re.I)]
    if len(anchors)==1 and anchors[0] in captions:
        start=anchors[0]
        stop=next((i for i in captions if i>start),len(rows))
        if len(captions)>1 and any(r['numbers'] for r in rows[start+1:stop]):
            return rows[start+1:stop],True
    if not columns:return rows,len(captions)<2
    headers=[i for i,r in enumerate(rows) if all(any(clean(c).casefold()==t.casefold() for _,t,_ in r['words']) for c in columns)]
    if len(headers)<=1:return rows,len(captions)<2
    if len(anchors)!=1:return rows,False
    a=anchors[0]
    if a in captions:
        start=next((i for i in headers if i>a),None)
    else:
        start=next((i for i in reversed(headers) if i<=a),None)
    if start is None:return rows,False
    return rows[start:next((i for i in headers if i>start),len(rows))],True

def inspect(page,options,columns=None,quote=""):
    """No numeric correction by nearest value. Ambiguous locations stay unverified."""
    if not options.get('table') and not options.get('chart'):return []
    records=[]
    rows=lines(page)
    if columns is None:
        # Infer only an explicit, simultaneous set of original headings. Row
        # categories and series names are often transposed in research charts.
        names=list(options['chart']['series']) if options.get('chart') else list(options['table'][0][1:])
        if len(names)>=2 and all(isinstance(n,str) and clean(n) for n in names):
            desired={clean(n).casefold() for n in names}
            if len(desired)==len(names) and any(desired<={w[1].casefold() for w in r['words']} and not r['numbers'] for r in rows):
                columns=names
    if columns is not None:
        count=len(options['chart']['series']) if options.get('chart') else len(options['table'][0])-1
        if not isinstance(columns,list) or len(columns)!=count or not all(isinstance(x,str) and x.strip() for x in columns):
            raise ValueError('Supply one original column heading per series or non-label column')
    rows,scoped=table_scope(rows,quote,columns)
    numeric=[line for line in rows if line['numbers']]
    for label,series,j,raw in points(options):
        value,unit=parse_number(raw)
        if value is None:
            if re.search(r'\d',str(raw)):
                records.append(dict(row=label,series=series,raw=raw,match='complex_value',verified=False))
            continue
        heading=columns[j] if columns else None
        item=dict(row=label,series=series,raw=raw,column=heading,verified=False)
        records.append(item)
        candidates=[r for r in numeric if contains(r['text'],label)]
        if series and candidates:
            both=[r for r in candidates if contains(r['text'],series)]
            if both:candidates=both
        def hits(scope):
            return [(r,x,u,box) for r in scope for x,num,u,box in r['numbers'] if num==value]
        pagehits=hits(numeric)
        exact=hits(candidates)
        # Do not treat occurrence elsewhere (or in a different column) as proof.
        if not pagehits:
            item['match']='number_absent'
        elif candidates and not exact:
            item['match']='wrong_row'
        elif len(exact)!=1:
            item['match']='ambiguous_row' if exact else 'page_only'
        else:
            row,x,actual_unit,box=exact[0]
            item.update(match='row_value',box=box,matched_row=row['text'][:160])
            if unit and actual_unit and unit!=actual_unit:
                item['match']='wrong_unit'
                continue
            if heading:
                centers=[(r['y'],cx) for r in rows if r['y']<row['y']
                         for cx,t,_ in r['words'] if t.casefold()==clean(heading).casefold()]
                nearest=max((cy for cy,_ in centers),default=None)
                aligned=[(cy,cx) for cy,cx in centers if cy==nearest and abs(cx-x)<=max(9,(box[2]-box[0])*.55)]
                if not scoped or len(aligned)>1:item['match']='ambiguous_table'
                elif aligned:
                    item.update(match='row_column_value',verified=True)
                elif centers:item['match']='wrong_column'
                else:item['match']='unknown_column'
            elif scoped:
                # Single series / uninferred heading: bind by the header row geometry.
                heads=[r for r in rows if r['y']<row['y'] and not r['numbers'] and len(r['words'])>=2]
                if heads:
                    hr=max(heads,key=lambda r:r['y'])
                    cols=sorted(((cx,t) for cx,t,_ in hr['words']),key=lambda z:z[0])
                    near=[t for cx,t in cols if abs(cx-x)<=max(9,(box[2]-box[0])*.55)]
                    if len(near)==1:
                        item.update(column=near[0],match='row_column_value',verified=True)
                    elif len(near)>1:item['match']='ambiguous_table'
                    else:item['match']='unknown_column'
        if item['match'] in ('wrong_row','number_absent','wrong_column','wrong_unit'):
            item['candidates']=[line['text'][:160] for line in candidates[:3]]
    return records
