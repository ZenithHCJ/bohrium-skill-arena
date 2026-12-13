"""Compare actual vector IDs, paths, arrow tips and labels to a separate reviewed scene."""
from pathlib import Path
import json, re, sys, math
import xml.etree.ElementTree as ET
import pymupdf
from PIL import Image
from route import prepare,load,need,STYLES,digest

def check(folder,scene,source,vectors_only=False):
    plan=prepare(scene,source)
    need(load(folder/'scene.json')==scene,'Scene changed')
    saved=None if vectors_only else load(folder/'evidence.json')
    if not vectors_only:need(saved==json.loads(json.dumps(plan)),'Evidence changed')
    def objects(ext):
        el=[x for x in ET.parse(folder/('figure.'+ext)).iter() if x.get('id')]
        ids={x.get('id'):x for x in el}
        need(len(ids)==len(el),'Duplicate ID '+ext)
        return ids
    draw,svg=objects('drawio'),objects('svg')
    def visible(item,hidden=False):
        if item.tag.split('}')[-1]=='g':need(not item.get('transform'),'Unexpected group transform')
        style=re.sub(r'\s+','',item.get('style','')).lower()
        gone=hidden or item.get('display')=='none' or item.get('visibility')=='hidden' or item.get('opacity') in ('0','0.0')
        gone=gone or 'display:none' in style or 'visibility:hidden' in style or bool(re.search(r'(?:^|;)(?:fill-|stroke-)?opacity:0(?:\.0+)?(?:;|$)',style))
        if gone and item.tag.split('}')[-1] in ('path','text','polygon','use'):
            raise ValueError('Hidden SVG content')
        for child in item:visible(child,gone)
    visible(ET.parse(folder/'figure.svg').getroot())
    for key,item in draw.items():
        if item.get('parent')=='layer-Notes' and key.endswith(('-a','-b')):continue
        need(item.get('visible')!='0' and 'opacity=0;' not in item.get('style',''),'Hidden cell '+key)
    def label(k):
        return ''.join(''.join(t.itertext()) for t in svg[k].findall('.//{*}text'))
    def norm(s):return ''.join(s.split())
    def points(k):
        item=svg[k]
        path=item.find('{*}path')
        need(not item.get('transform') and not path.get('transform'),'Unexpected transform '+k)
        nums=list(map(float,re.findall(r'-?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:e[-+]?\d+)?',path.get('d'))))
        return list(zip(nums[::2],nums[1::2]))
    def same(a,b):return len(a)==len(b) and all(math.dist(p,q)<.02 for p,q in zip(a,b))
    def anchor(key,x,y,allowance=0):
        texts=svg[key].findall('.//{*}text')
        need(bool(texts),'No text '+key)
        for t in texts:
            if t.get('x') is None:
                tr=re.fullmatch(r'translate\(([-.0-9]+) ([-.0-9]+)\)',t.get('transform',''))
                need(tr and x-allowance<=float(tr[1])<=x and abs(float(tr[2])-y)<30,'Moved multiline '+key)
                continue
            need(abs(float(t.get('x'))-x)<.1 and abs(float(t.get('y'))-y)<22,'Moved text '+key)
            need(t.get('transform','rotate(-0 ').startswith(('rotate(-0 ','rotate(0 ')),'Rotated text '+key)
    for k,val,x,y in plan['tags']:
        anchor(k+'-tag',x,y)
        tag=draw[k+'-tag'].find('mxGeometry')
        need(all(abs(float(tag.get(a))+float(tag.get(b))/2-v)<.05 for a,b,v in [('x','width',x),('y','height',y)]),'Moved tag '+k)
    labels=[]
    need({k for k,v in draw.items() if v.get('parent')=='layer-Units'}=={n['id'] for n in scene['nodes']},'Unit inventory')
    need({k for k,v in draw.items() if v.get('parent')=='layer-Links'}=={e['id'] for e in scene['edges']},'Link inventory')
    for n in scene['nodes']:
        k=n['id']
        name=(str(n['step']).zfill(2) if 'step' in n else '')+norm(n['label'])
        detail=norm(n.get('detail',''))
        need(norm(label(k+'-name'))==name and (not detail or norm(label(k+'-detail'))==detail)
             and norm(draw[k].get('value'))==name+detail,'Wrong label '+k)
        labels.append(name+detail)
        g=draw[k].find('mxGeometry')
        need(all(abs(float(g.get(a))-b)<.01 for a,b in zip(('x','y','width','height'),(n['x']-n['w']/2,n['y']-n['h']/2,n['w'],n['h']))),'Moved '+k)
        xs,ys=zip(*points(k))
        need(same([(min(xs),min(ys)),(max(xs),max(ys))],[(n['x']+i*n['w']/2,n['y']+i*n['h']/2) for i in (-1,1)]),'Moved SVG body '+k)
        tx=n['x']+(27 if n.get('symbol') else 0)
        anchor(k+'-name',tx,n['y']-11 if detail else n['y'],n['w']/2)
        if detail:anchor(k+'-detail',tx,n['y']+min(n['h']/2-19,24),n['w']/2)
        from route import channels
        for index,(y,direction) in enumerate(channels(n)):
            mark=k+'-channel-'+str(index)
            dx=direction*(n['w']/2-12)
            x=n['x']
            side='east' if direction==1 else 'west'
            need(draw[mark].get('parent')==k and 'direction='+side+';' in draw[mark].get('style'),'Wrong channel '+k)
            need(same(points(mark),[(x-dx,y),(x+dx-8*direction,y)]) and same(points(mark+'-tip'),[(x+dx,y),(x+dx-11*direction,y-5),(x+dx-11*direction,y+5)]),'Channel direction '+k)
        if n.get('symbol'):
            import symbols
            mark=k+'-symbol'
            need(draw[mark].get('parent')==k and 'shape='+symbols.stencil(n['symbol'])+';' in draw[mark].get('style'),'Wrong instrument '+k)
            for i,line in enumerate(symbols.glyph(n['symbol'])):
                expected=[(n['x']-n['w']/2+10+x,n['y']-20+y) for x,y in line]
                need(same(points(mark+'-'+str(i)),expected),'Changed symbol '+k)
    for ix,jump in enumerate(plan['crossings']):
        gap=svg['gap-'+str(ix)].find('{*}path')
        need('jumpStyle=gap;' in draw[jump['over']].get('style') and '#ffffff' in gap.get('style','').lower(),'Missing crossing gap')
        cx,cy=jump['at']
        need(math.dist(points('gap-'+str(ix))[0],(cx,cy-6.5))<.05,'Moved crossing gap')
    for e in scene['edges']:
        k=e['id']
        cell=draw[k]
        need((cell.get('source'),cell.get('target'))==(e['src'],e['dst']),'Misbound '+k)
        path=plan['paths'][k]
        pts=path['points']
        bends=[(float(p.get('x')),float(p.get('y'))) for p in cell.findall('.//mxPoint')]
        need(same(bends,pts[1:-1]),'Bends changed '+k)
        style=dict(s.split('=',1) for s in cell.get('style').split(';') if '=' in s)
        for key in ('exit','entry'):
            need(tuple(float(style[key+a]) for a in 'XY')==path[key],'Port changed '+k)
        kind=e['kind']
        color,dash=STYLES[kind]
        arrow=kind!='assembly'
        svgstyle=svg[k].find('{*}path').get('style','').lower()
        need(style['strokeColor']==color and color.lower() in svgstyle and ('stroke-dasharray' in svgstyle)==bool(dash)
             and style['dashed']==str(int(bool(dash))) and style['endArrow']==('block' if arrow else 'none'),'Wrong flow style '+k)
        x,y=pts[-1]
        u,v=pts[-2]
        dx,dy=(x>u)-(x<u),(y>v)-(y<v)
        end=(x-7*dx,y-7*dy) if arrow else (x,y)
        need(same(points(k),pts[:-1]+[end]),'SVG shaft '+k)
        need((k+'-tip' in svg)==arrow,'Wrong marker '+k)
        if arrow:need(color.lower() in svg[k+'-tip'].find('{*}path').get('style','').lower() and same(points(k+'-tip'),[(x,y),(x-11*dx-5*dy,y-11*dy+5*dx),(x-11*dx+5*dy,y-11*dy-5*dx)]),'Reversed tip '+k)
        if e.get('tag'):need(draw[k+'-tag'].get('value')==label(k+'-tag')==e['tag'],'Wrong condition '+k)
        need(draw['key-'+kind].get('value')==label('key-'+kind)==scene.get('legend',{}).get(kind,kind.title()),'Legend mismatch')
        need(color.lower() in svg['legend-'+kind].find('{*}path').get('style','').lower() and color in draw['legend-'+kind].get('style'),'Legend paint')
    if vectors_only:return
    with Image.open(folder/'figure.png') as im:
        im.load()
        need(all(abs(x-y*plan['dpi']/72)<=1 for x,y in zip(im.size,plan['size'])),'Wrong dimensions')
        need(abs(im.info['dpi'][0]-plan['dpi'])<1 and im.convert('L').getextrema()[0]<180,'Blank or wrong DPI')
    with pymupdf.open(folder/'figure.pdf') as doc:
        page=doc[0]
        need(len(doc)==1 and math.dist((page.rect.width,page.rect.height),plan['size'])<.1,'PDF page')
        need(page.get_fonts() and all(doc.extract_font(f[0])[3] for f in page.get_fonts()),'PDF embedding')
        words=norm(page.get_text())
        need(all(t in words for t in labels),'Missing PDF text')
        pix=page.get_pixmap(matrix=pymupdf.Matrix(.5,.5),alpha=False)
        from PIL import ImageChops,ImageStat
        rendered=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        dims=(max(1,pix.width//6),max(1,pix.height//6))
        with Image.open(folder/'figure.png') as raster:
            delta=ImageChops.difference(rendered.resize(dims),raster.convert('RGB').resize(dims))
            need(max(ImageStat.Stat(delta).mean)<5 and max(hi for _,hi in delta.getextrema())<95,'PDF and PNG disagree')
    audit=folder/'audit.json'
    if audit.exists():
        hashes=load(audit)['hashes']
        for ext in ['png','pdf','drawio','svg']:
            f=folder/('figure.'+ext)
            need(digest(f)==hashes[f.name],'Changed export '+ext)
    return dict(nodes=len(scene['nodes']),edges=len(scene['edges']),review_crossings=plan['crossings'],structural_check=True)

if __name__=='__main__':
    folder,scene,source=map(Path,sys.argv[1:])
    print(check(folder,load(scene),source))
