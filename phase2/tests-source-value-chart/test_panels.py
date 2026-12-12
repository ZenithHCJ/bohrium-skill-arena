import sys, json, subprocess, os, uuid
from pathlib import Path
root=Path(__file__).resolve().parents[2]
scripts=root/'submission-phase2/source-value-chart/scripts'
if not scripts.exists():
    scripts=Path(__file__).resolve().parents[1]/'source-value-chart/scripts'
sys.path[:0]=[str(root/'.local/chart-deps'),str(scripts)]
sys.dont_write_bytecode=True
import panels, edit_svg
out=Path(__file__).resolve().parent/'panel-tests'
out.mkdir(exist_ok=True)
src=out/'study.csv'
src.write_text("""hour,stage,a,al,ah,b,bl,bh,ya,yb
4,Late,6.1,5.5,7.3,8.2,7.8,9.1,74,86
0,Start,2,1.7,2.5,2.3,1.8,2.7,31,34
2,Middle,4.1,3.6,5,5.8,5.2,7,52,71
""",encoding='utf8')
a=dict(id="A",kind="line",title="Response over time",x="hour",xlabel="Time (h)",ylabel="Signal (a.u.)",order="x",interval="Supplied 95% CI",
       series=[dict(name="Control",y="a",low="al",high="ah"),dict(name="Treatment",y="b",low="bl",high="bh")])
b=dict(id="B",kind="bar",title="Yield by time",order="x",x="hour",xlabel="Time (h)",ylabel="Yield (%)",
       series=[dict(name="Treatment",y="yb"),dict(name="Control",y="ya")])
spec=dict(panels=[a,b],palette={"Control":"#225B89","Treatment":"#C0512A"},dpi=150)
def run(obj,name):
    path=out/(name+'.json')
    path.write_text(json.dumps(obj,indent=2),encoding='utf8')
    return panels.render(src,path,out/name)
checks=[]
def check(label,test):
    if not test: raise AssertionError(label)
    checks.append(label)
def reject(label,fn):
    try: fn()
    except ValueError: checks.append(label)
    else: raise AssertionError(label)
dest=out/'paired'
result=run(spec,'paired')
m=result['mapping']
check('source row after sorting',m[0]['record']==2 and m[0]['y']==2)
check('asymmetric interval',m[2]['bounds']==[5.5,7.3])
check('original columns',m[2]['columns']==dict(x='hour',y='a',low='al',high='ah'))
check('reversed group order',m[6]['series']=='Treatment' and m[6]['y']==34 and m[6]['record']==2)
check('complete coverage',len(m)==12 and len({(v['panel'],v['series'],v['record']) for v in m})==12)
check('aligned panels',abs(result['axes'][0][1]-result['axes'][1][1])<1e-8)
check('no CSV edits',(dest/'input.csv').read_bytes()==src.read_bytes())
for key,update in [('duplicate id',dict(id='B')),('missing meaning',dict(interval='')),('reversed endpoints',dict(series=[dict(name='Control',y='a',low='ah',high='al')])),('missing group',dict(series=[dict(name='Other',y='a')]))]:
    reject(key,lambda:run(dict(spec,panels=[dict(a,**update),b]),'invalid'))
svg=out/'source.svg'
svg.write_text("""<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100"><!-- μ -->
<rect id="data" width="80" height="90" fill="#123456"/>
<path id="guide" d="M100 10L160 80" style="stroke: #123456; stroke-width: 2"/></svg>""",encoding='utf8')
edited=out/('guide-'+uuid.uuid4().hex+'.svg')
edit_svg.edit(svg,'guide','stroke','#123456','#BB2200',edited)
check('only requested bytes changed',edited.read_bytes()==svg.read_bytes().replace(b'stroke: #123456',b'stroke: #BB2200'))
for label,target,prop,old,new in [('wrong prior','guide','stroke','red','#000000'),('geometry','guide','d','x','y'),('absent','other','fill','#123456','#000000')]:
    reject(label,lambda:edit_svg.edit(svg,target,prop,old,new,out/'invalid.svg'))

from PIL import Image
import matplotlib,compare_exports
wasm=Path(os.getenv('RESVG_WASM_DIR',root/'.local/research/resvg-wasm'))
def rasterize(folder):
    with Image.open(folder/'figure.png') as png: width=png.width
    subprocess.run(['node',str(Path(__file__).with_name('render_svg.mjs')),str(wasm.resolve()),str(Path(matplotlib.get_data_path())/'fonts/ttf'),str(folder),str(width)],check=True)
    return compare_exports.verify(folder,folder/'svg-preview.png')
scores=rasterize(dest)
print(scores)
check('three renderings agree',not scores['review_required'])
check('editable labels matched',scores['svg_labels']>=20)
from PIL import ImageDraw
with Image.open(dest/'svg-preview.png') as original:
    altered=original.copy()
    ImageDraw.Draw(altered).rectangle((850,150,1319,435),fill='white')
    altered.save(out/'missing.png')
check('missing marks detected',compare_exports.verify(dest,out/'missing.png')['review_required'])
patch=out/('bar-'+uuid.uuid4().hex+'.svg')
edit_svg.edit(dest/'figure.svg','mark-B-0-0/path','fill','#c0512a','#A74220',patch)
check('exactly one bar changed',patch.read_bytes().count(b'#A74220')==1 and patch.read_bytes().replace(b'#A74220',b'#c0512a')==(dest/'figure.svg').read_bytes())
replay=out/'replayed'
env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(root/'.local/chart-deps'),os.environ.get('PYTHONPATH','')]))
subprocess.run([sys.executable,str(dest/'panels.py'),str(dest/'input.csv'),str(dest/'spec.json'),str(replay)],env=env,check=True)
check('delivered source reproduces image',(replay/'figure.png').read_bytes()==(dest/'figure.png').read_bytes())
quad=run(dict(spec,panels=[a,b,dict(a,id='C',kind='scatter'),dict(b,id='D')]),'grid')
check('grid columns aligned',all(abs(quad['axes'][i][0]-quad['axes'][i+2][0])<1e-8 for i in (0,1)))
check('grid maps each record',len(quad['mapping'])==24)
print(len(checks),'passed')
(out/'report.json').write_text(json.dumps(dict(checks=checks,passed=len(checks),metrics=scores,scope='Synthetic local tests'),indent=2),encoding='utf8')
