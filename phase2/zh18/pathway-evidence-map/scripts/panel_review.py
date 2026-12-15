"""Read native entity geometry back from each of the four panel exports."""
import hashlib,json,math,re
import pymupdf
from PIL import Image


def need(ok,message):
    if not ok:
        raise ValueError(message)


def clean(text):
    return ''.join(text.split())


def properties(element,delimiter):
    return {k.strip():v.strip() for k,v in (t.split(delimiter,1)
            for t in element.get('style','').split(';') if delimiter in t)}


def label_position(t):
    tr=t.get('transform','').strip()
    if tr.startswith('translate'):
        m=re.fullmatch(r'translate\(([-.0-9]+)[ ,]+([-.0-9]+)\)',tr)
        need(m and t.get('x') is None and t.get('y') is None,'Unexpected label transform')
        return float(m[1]),float(m[2])
    need(not tr or re.fullmatch(r'rotate\(-?0(?:\.0+)?(?:[ ,]+[-.0-9]+){0,2}\)',tr),
         'Unexpected label rotation')
    return float(t.get('x')),float(t.get('y'))


def verify_nodes(folder,model,cells,svg,points):
    page_info=model['export']
    width,height=page_info['width_pt'],page_info['height_pt']
    layout=json.loads((folder/'layout.json').read_text(encoding='utf-8-sig'))
    with pymupdf.open(folder/'figure.pdf') as doc,Image.open(folder/'figure.png') as raster:
        need(len(doc)==1 and math.dist((doc[0].rect.width,doc[0].rect.height),(width,height))<.1,
             'PDF page size')
        scale=page_info['dpi']/72
        need(abs(raster.width-width*scale)<=1 and abs(raster.height-height*scale)<=1,'PNG size')
        paths=[(p['rect'],p['fill']) for p in doc[0].get_drawings() if p.get('fill')]
        words=doc[0].get_text('words')
        for node in model['nodes']:
            k=node['id']
            target=node['display_label']
            cell=cells[k]
            need(cell.get('value')==target,'draw.io label '+k)
            geom=cell.find('mxGeometry')
            x,y,w,h=[float(geom.get(a)) for a in ('x','y','width','height')]
            need(math.dist((x,y,w,h),layout[k])<.02 and 0<=x<x+w<=width and 0<=y<y+h<=height,
                 'Entity bounds '+k)
            rect=(x,y,x+w,y+h)
            xs,ys=zip(*points(k))
            need(math.dist(rect,(min(xs),min(ys),max(xs),max(ys)))<.05,'SVG entity position '+k)
            shape=svg[k].find('{*}path')
            color=properties(shape,':').get('fill','').lower()
            need(re.fullmatch('#[0-9a-f]{6}',color) and color==properties(cell,'=')['fillColor'].lower()
                 and color==node.get('fill',color).lower(),'Entity fill '+k)
            group=svg[k+'-label']
            texts=group.findall('.//{*}text')
            need(not group.get('transform') and texts and
                 clean(''.join(''.join(t.itertext()) for t in texts))==clean(target),'SVG label '+k)
            for t in texts:
                u,v=label_position(t)
                need(x<=u<=x+w and y<=v<=y+h,'Label outside entity '+k)
                if properties(t,':').get('text-anchor')=='middle':
                    need(abs(u-x-w/2)<.05,'Misaligned label '+k)
            rgb=tuple(bytes.fromhex(color[1:]))
            need(any(math.dist(tuple(box),rect)<.15 and
                     math.dist(rgb,[255*c for c in fill])<2 for box,fill in paths),'PDF shape or fill '+k)
            inside=[t[4] for t in words if x<=(t[0]+t[2])/2<=x+w and y<=(t[1]+t[3])/2<=y+h]
            need(clean(''.join(inside))==clean(target),'PDF label or position '+k)
            crop=raster.crop(tuple(round(a*scale) for a in rect)).convert('RGB')
            need(sum(n for n,c in (crop.getcolors(65536) or [])
                 if math.dist(c,rgb)<3)>.25*crop.width*crop.height,'PNG fill or position '+k)
    for ext,expected in page_info.get('preview_sha256',{}).items():
        need(ext in ('png','pdf') and hashlib.sha256((folder/('figure.'+ext)).read_bytes()).hexdigest()==expected,
             'Preview changed '+ext)
