import sys, json, shutil, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
root = Path(__file__).resolve().parents[2]
here = Path('chart-test-results').resolve() if not (root/'submission-phase2').exists() else Path(__file__).resolve().parent
here.mkdir(exist_ok=True)
sys.path[:0] = [str(root/'.local/chart-deps'),str(root/'submission-phase2/source-value-chart/scripts')]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source-value-chart/scripts'))
sys.dont_write_bytecode=True
import chart, pymupdf
from PIL import Image
checks=[]
def check(name,ok):
    if not ok: raise AssertionError(name)
    checks.append(name)
def reject(name,call):
    try: call()
    except ValueError: checks.append(name)
    else: raise AssertionError(name)
def dump(name,obj):
    path=here/name
    path.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    return path
csv=here/'example.csv'
csv.write_text('time,group,response,sd\n2,Control,3.5,0.4\n0,Control,2,0.2\n4,Control,3,0.25\n0,Treatment,2,0.25\n2,Treatment,4.3,0.3\n4,Treatment,5.1,0.5\n',encoding='utf8')
spec=dict(x='time',y='response',series='group',error='sd',error_meaning='SD (synthetic)',xlabel='Time (h)',ylabel='Response (a.u.)',dpi=150,size_inches=[6.4,3.6],title='Response over time',colors=['#20568A','#C35228'])
for kind in ['line','bar','scatter']:
    s=dict(spec,kind=kind,order='x')
    dest=here/kind
    r=chart.build(csv,dump(kind+'.json',s),dest)
    m=r['mapping']
    check(kind+' row mapping',len(m)==6 and m[0]['source']=='example.csv record 1' and m[0]['error_bounds']==[3.1,3.9])
    check(kind+' legend',r['legend']=={'Control':'#20568a','Treatment':'#c35228'})
    check(kind+' points',m[0].get('point_index')=={'bar':None,'line':1,'scatter':0}[kind])
    png=Image.open(dest/'figure.png')
    png.load()
    check(kind+' pixels',png.size==(960,540) and png.convert('L').getextrema()[0]<70 and abs(png.info['dpi'][0]-150)<1)
    doc=pymupdf.open(dest/'figure.pdf')
    check(kind+' PDF',len(doc)==1 and 'Treatment' in doc[0].get_text() and doc[0].get_pixmap().width==461)
    check(kind+' embedded font',all(doc.extract_font(f[0])[3] for f in doc[0].get_fonts()))
    doc.close()
    svg=ET.parse(dest/'figure.svg')
    check(kind+' editable SVG',{'Time (h)','Response (a.u.)','Treatment','Control'} <= {e.text for e in svg.iter('{http://www.w3.org/2000/svg}text')})
    check(kind+' error paths',sum(e.get('id','').startswith('errors-') for e in svg.iter())==2)
s=dict(spec,kind='line')
edited=here/'edit'
if edited.exists(): edited=here/('edit-'+str(__import__('time').time_ns()))
patch=dump('style.json',dict(colors=['#315C55','#995398'],line_width=2.4))
b=chart.restyle(here/'line',patch,edited)
check('style preserves original bytes',(edited/'example.csv').read_bytes()==csv.read_bytes())
check('new colors',b['legend']['Treatment']=='#995398')
check('exact change set',set(json.loads((edited/'changes.json').read_text())['changes'])=={'colors','line_width'})
reject('unit edit',lambda:chart.restyle(here/'line',dump('bad.json',{'ylabel':'Other'}),here/'bad'))
for name,changes in [('same color',dict(colors=['red','#ff0000'])),('bounds',dict(ylim=[0,5.3])),('log',dict(yscale='log',ylim=[0,6])),('undefined SD',dict(error_meaning='')),('missing palette',dict(colors=['red']))]:
    reject(name,lambda:chart.build(csv,dump('bad.json',{**s,**changes}),here/'bad-render'))
d=chart.source_rows(csv,s)
check('source order',chart.prepare(d,s)[0]['Control'][0]['x']==2)
for field,value in [('response',float('nan')),('time',None),('sd',-1),('group','')]:
    fresh=chart.source_rows(csv,s)
    fresh['rows'][0]['values'][field]=value
    reject('invalid '+field,lambda:chart.prepare(fresh,s))
tmp=here/'tamper-check'
tmp.mkdir(exist_ok=True)
if tmp.is_dir():
    for f in ['spec.json','example.csv','provenance.json']:shutil.copy(here/'line'/f,tmp)
    (tmp/'example.csv').write_text('tampered')
    reject('modified source',lambda:chart.restyle(tmp,patch,here/'bad'))
if Path('C:/Windows/Fonts/msyh.ttc').exists():
    cn=dict(s,font='Microsoft YaHei',xlabel='时间 (h)',ylabel='响应值 (a.u.)',title='各组响应随时间的变化',order='x')
    chart.build(csv,dump('cn.json',cn),here/'cn')
    check('CJK text','各组响应随时间的变化' in (here/'cn/figure.svg').read_text(encoding='utf8'))
check('point styles distinct',len({e.get('id') for e in ET.parse(here/'line/figure.svg').iter() if e.get('id','').startswith('series-')})==2 and len({e.get('href') or e.get('{http://www.w3.org/1999/xlink}href') for g in ET.parse(here/'line/figure.svg').iter() if g.get('id','').startswith('series-') for e in g.iter('{http://www.w3.org/2000/svg}use')})==2)
reject('unattached error caption',lambda:chart.prepare(d,{**s,'error':None}))
# Adversarial fixtures exercise properties missed by metadata or text-only checks.
dense=here/'dense.csv'
dense.write_text('condition,value\n'+''.join(f'Condition {i:02d} (48 h),{i+1}\n' for i in range(8)),encoding='utf8')
bars=dict(kind='bar',x='condition',y='value',xlabel='Condition',ylabel='Yield (%)',size_inches=[6.4,4.2],dpi=120)
def fixture(name,source,settings):
    return chart.build(source,dump(name+'.json',settings),here/name)
for case,settings in [
    ('white',dict(colors=['white','#0072b2'])),
    ('zero_markers',dict(kind='scatter',marker_size=0)),
    ('overflow',dict(title='Excessively long label '*14)),
    ('zero_line_width',dict(series='group',line_width=0)),
    ('negative_markers',dict(kind='scatter',marker_size=-1))]:
    reject(case,lambda:fixture(case,csv,{**s,**settings}))
reject('explicit horizontal collision',lambda:fixture('flat',dense,dict(bars,rotation=0)))
r=fixture('dense_auto',dense,bars)
check('automatic repair',r['layout']['rotation']!=0)
check('eight categories preserved',len(r['mapping'])==8 and all(f'Condition {i:02d} (48 h)' in (here/'dense_auto/figure.svg').read_text(encoding='utf8') for i in range(8)))
reject('scatter linewidth has no effect',lambda:chart.restyle(here/'scatter',dump('ignored.json',{'line_width':3}),here/'unused'))
import os,subprocess
env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(root/'.local/chart-deps'),os.environ.get('PYTHONPATH','')]))
def cli(script,*args):
    return subprocess.run([sys.executable,str(script),*map(str,args)],cwd=here,env=env,capture_output=True)
result=cli(chart.__file__,csv,here/'line.json',here/'cli')
check('standalone CLI',result.returncode==0 and (here/'cli/figure.pdf').is_file())
rerun=cli(here/'cli/chart.py',here/'cli/example.csv',here/'cli/spec.json',here/'reproduced')
check('rebuild from delivered files',rerun.returncode==0 and (here/'cli/figure.png').read_bytes()==(here/'reproduced/figure.png').read_bytes())
check('layout uses requested DPI',r['layout']['canvas_px']==list(Image.open(here/'dense_auto/figure.png').size))
import matplotlib.pyplot as plt
check('failed renders close figures',not plt.get_fignums())
print(len(checks),'passed')
dump('results.json',dict(passed=len(checks),checks=checks,scope='Synthetic local fixtures only'))
