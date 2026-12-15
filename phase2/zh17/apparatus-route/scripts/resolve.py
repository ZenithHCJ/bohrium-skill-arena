"""Conservative reconciliation for a reviewed CSV with explicitly ranked sources."""
from decimal import Decimal,InvalidOperation
from fractions import Fraction
import csv,sys,json,hashlib
from pathlib import Path
from collections import defaultdict

# dimension, base unit, factor, offset
UNITS={}
for quantity,base,factors in [
    ('power','W',{'W':1,'mW':'0.001','kW':1000,'MW':1000000}),
    ('length','m',{'m':1,'km':1000,'cm':'0.01','mm':'0.001','µm':'0.000001','nm':'0.000000001'}),
    ('volume flow','L/min',{'mL/min':'0.001','L/min':1,'L/h':'1/60','L/s':60,'mL/s':'3/50'}),
    ('pressure','Pa',{'Pa':1,'kPa':1000,'MPa':1000000,'bar':100000,'mbar':100,'Torr':'101325/760','mTorr':'101325/760000'}),
    ('time','s',{'s':1,'min':60,'h':3600,'ms':'0.001','µs':'0.000001','ns':'0.000000001'}),
    ('frequency','Hz',{'Hz':1,'kHz':1000,'MHz':1000000}),
    ('speed','m/s',{'m/s':1,'mm/s':'0.001','cm/s':'0.01'}),
    ('temperature','°C',{'°C':1,'K':1})]:
    for unit,factor in factors.items():
        UNITS[unit]=(quantity,base,Fraction(factor),Fraction('-273.15') if unit=='K' else 0)


def number(value):
    if value.denominator==1:return value.numerator
    return float(value)


def decide(rows):
    groups=defaultdict(list)
    seen=set()
    for row in rows:
        if not row['id'] or row['id'] in seen:raise ValueError('Missing or duplicate source row')
        if not row['source'].strip() or int(row['rank'])<1:raise ValueError('Missing source or invalid rank')
        seen.add(row['id'])
        key=tuple(row[k].strip() for k in ('entity','parameter','context'))
        if not all(key):raise ValueError('Missing identity or scope')
        groups[key].append(row)
    if not groups:raise ValueError('Empty ledger')
    results=[]
    for key,items in groups.items():
        top=min(int(r['rank']) for r in items)
        parsed=[]
        for row in items:
            unit=row['unit'].strip()
            report=dict(row,normalized=None,normalized_unit=None)
            exact=None
            if not row['value'].strip():problem='missing value'
            elif not unit:problem='missing unit'
            elif unit not in UNITS:problem='unsupported unit'
            else:
                dim,base,factor,offset=UNITS[unit]
                try:
                    x=Decimal(row['value'])
                    if not x.is_finite() or abs(x.adjusted())>100:raise ValueError()
                    exact=(base,Fraction(x)*factor+offset)
                    problem=None
                    report.update(normalized=number(exact[1]),normalized_unit=base,exact=str(exact[1]))
                except (ValueError,InvalidOperation):problem='invalid number'
            report['issue']=problem
            parsed.append((int(row['rank']),exact,report))
        winners={v for r,v,_ in parsed if r==top}
        missing=[item['issue'] for r,v,item in parsed if r==top and v is None]
        selected=None
        if missing:reason=', '.join(sorted(set(missing)))+' at highest priority'
        elif len(winners)!=1:reason='conflicting values or dimensions at equal priority'
        else:
            selected=next(iter(winners))
            reason='unique normalized value at highest priority'
        units={v[0] for _,v,_ in parsed if v}
        conflicts=[row['id'] for r,v,row in parsed if (v!=selected if selected else r==top)]
        if selected and conflicts:reason+='; dissent or incomplete evidence retained'
        results.append(dict(entity=key[0],parameter=key[1],context=key[2],status='selected' if selected else 'unresolved',
                     selected=number(selected[1]) if selected else None,unit=selected[0] if selected else (next(iter(units)) if len(units)==1 else None),
                     reason=reason,conflicts=conflicts,records=[row for _,_,row in parsed]))
    return results


def reconcile(path,out):
    raw=Path(path).read_bytes()
    with Path(path).open(encoding='utf-8-sig',newline='') as f:items=decide(csv.DictReader(f))
    dest=Path(out)
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'decisions.json').write_text(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(),decisions=items),ensure_ascii=False,indent=2),encoding='utf8')
    lines=['# Parameter review','']
    for d in items:
        lines.append('## '+' · '.join(d[k] for k in ('entity','parameter','context')))
        lines.append('')
        lines.append(('Unresolved' if d['selected'] is None else str(d['selected'])+' '+d['unit'])+' — '+d['reason']+'.')
        lines.append('')
        for r in d['records']:
            lines.append('- '+r['id']+' ('+r['source']+', rank '+r['rank']+') '+r['value']+' '+r['unit']+' → '+(r['issue'] or str(r['normalized'])+' '+r['normalized_unit']))
        lines.append('')
    (dest/'notes.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':reconcile(*sys.argv[1:])
