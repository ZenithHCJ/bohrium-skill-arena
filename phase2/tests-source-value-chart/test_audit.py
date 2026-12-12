"""Offline regression and prior-version diagnostics. Run test_panels.py separately."""
import importlib.util
import json
import os
from pathlib import Path
import random
import re
import sys
import time
import xml.etree.ElementTree as ET

base=Path(__file__).resolve().parent
root=base.parents[1]
scripts=root/'submission-phase2/source-value-chart/scripts'
if not scripts.exists():
    scripts=base.parent/'source-value-chart/scripts'
sys.path[:0]=[str(root/'.local/chart-deps'),str(scripts)]
sys.dont_write_bytecode=True
import chart, panels, summary_chart
from PIL import Image
import pymupdf

work=base/'audit-cases'
work.mkdir(exist_ok=True)
passed=[]
def check(key,ok):
    if not ok: raise AssertionError(key)
    passed.append(key)
def blocked(key,call,part):
    try: call()
    except ValueError as e:
        check(key,part.lower() in str(e).lower())
    else: raise AssertionError(key)
def put(name,body):
    path=work/name
    path.write_text(body if isinstance(body,str) else json.dumps(body),encoding='utf8')
    return path

matrix=put('matrix.csv','site,Spring,Summer,Autumn,Winter\nNorth,12,28,14,-4\nWest,9,21,12,3\nEast,18,27,17,6\nSouth,21,31,24,14\n')
heat=dict(kind='heatmap',title='Seasonal temperatures',unit='Temperature (°C)',label='site',
          columns=['Spring','Summer','Autumn','Winter'],range=[-5,35],dpi=140)
boxes=put('boxes.csv','sample,whislo,q1,med,q3,whishi\nAlpha,1,3,4,6,8\nBeta,2,4,7,9,11\nGamma,3,6,8,10,13\n')
box=dict(kind='box',title='Response by sample',label='sample',unit='Response (a.u.)',whisker_meaning='Supplied minimum and maximum',dpi=140)
def draw(data,spec):
    return summary_chart.render(data,put(spec['kind']+'.json',spec),work/spec['kind'])
for data,spec in [(matrix,heat),(boxes,box)]:
    kind=spec['kind']
    rec=draw(data,spec)
    folder=work/kind
    check(kind+' input',(folder/'input.csv').read_bytes()==data.read_bytes())
    with pymupdf.open(folder/'figure.pdf') as doc:
        check(kind+' PDF',spec['title'] in doc[0].get_text() and doc[0].get_pixmap().width==432)
    with Image.open(folder/'figure.png') as im:
        im.load()
        check(kind+' pixels',im.size==(840,504))
    svg=ET.parse(folder/'figure.svg')
    check(kind+' text',spec['title'] in [e.text for e in svg.iter('{http://www.w3.org/2000/svg}text')])
    if kind=='box':
        check('supplied median',rec['mapping'][1]['values']['med']==7 and len(rec['mapping'][1]['elements'])==6)
    else:
        check('matrix',len(rec['mapping'])==16 and rec['mapping'][3]['value']==-4)
blocked('clipped color range',lambda:draw(matrix,dict(heat,range=[0,35])),'range')
blocked('undefined whiskers',lambda:draw(boxes,dict(box,whisker_meaning='')),'whiskers')
blocked('quartile order',lambda:draw(put('invalid.csv',boxes.read_text().replace('3,4,6','3,8,6')),box),'record 1')
rng=random.Random(2789)
records=list(range(16))
rng.shuffle(records)
src=put('source.csv','t,y,lo,hi\n'+''.join(f'{x},{x-7},{x-9},{x-4}\n' for x in records))
a=dict(id='A',kind='line',title='Change',x='t',xlabel='Time (s)',ylabel='Change (m)',order='x',
       interval='Supplied range',series=[dict(name='Signal',y='y',low='lo',high='hi')])
b=dict(a,id='B',kind='bar',title='Change per step',rotation=90)
spec=dict(panels=[a,b],palette={'Signal':'#266890'},dpi=120,size_inches=[10,4])
out=work/'audit'
config=put('panels.json',spec)
result=panels.render(src,config,out)
check('geometry',result['svg_checks']==32)
check('sorted source',result['mapping'][0]['record']==records.index(0)+1)
file=out/'figure.svg'
truth=file.read_text(encoding='utf8')
for label,pattern in [('marker',r'id="mark-A-0".*?<use [^>]*? y="'),('bar',r'id="mark-B-0-0".*?<path d="M '),('interval',r'id="bounds-mark-A-0".*?<path d="M ')]:
    m=re.search(pattern+r'([0-9.]+)',truth,re.S)
    start,end=m.span(1)
    try:
        file.write_text(truth[:start]+str(float(m[1])+4)+truth[end:],encoding='utf8')
        blocked(label+' tamper',lambda:panels.verify_svg(out),'geometry')
    finally:
        file.write_bytes(truth.encode())
check('restored',panels.verify_svg(out)==32)
missing=put('missing.json',dict(spec,panels=[dict(a,x='time')]))
empty=put('empty.csv',src.read_text().replace(',',' ,',0).replace('\n'+str(records[0])+',','\n,',1))
cases=[('missing field',lambda mod:mod.render(src,missing,work/'bad'),'Panel A missing column'),
       ('empty field',lambda mod:mod.render(empty,config,work/'bad'),'record 1, column')]
baseline=Path(os.environ.get('CHART_BASELINE',base/'baseline-0b5fdb2'))/'panels.py'
evidence={}
for name,fn,message in cases:
    blocked(name,lambda:fn(panels),message)
    if baseline.exists():
        info=importlib.util.spec_from_file_location('prior',baseline)
        prior=importlib.util.module_from_spec(info)
        info.loader.exec_module(prior)
        evidence[name]={}
        for version,module in [('prior',prior),('current',panels)]:
            try: fn(module)
            except Exception as exc:
                evidence[name][version]=[type(exc).__name__,str(exc)]
blocked('single missing',lambda:chart.source_rows(src,dict(x='t',y='not_here',kind='scatter')),'check mapping')
blocked('single empty',lambda:chart.source_rows(empty,dict(x='t',y='y',kind='scatter')),'record 1')
report=dict(passed=len(passed),checks=passed,diagnostics=evidence)
put('audit-report.json',report)
print(len(passed),'passed',evidence)
