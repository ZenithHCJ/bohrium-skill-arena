"""Find shared wire segments and later solid masks in untransformed SVG polylines."""
import sys,json,re
from itertools import combinations
from xml.etree import ElementTree as ET
from pathlib import Path
def scan(path):
    lines=[]
    boxes=[]
    warnings=[]
    data=Path(path).read_bytes()
    if b'<!DOCTYPE' in data.upper():raise ValueError('DTD unsupported')
    for i,e in enumerate(ET.fromstring(data).iter()):
        if e.get('transform'):raise ValueError('flatten transforms on a copy first')
        k=e.tag.split('}')[-1]
        if k=='polyline':
            coords=list(map(float,re.split(r'[\s,]+',e.attrib['points'].strip())))
            if len(coords)%2:raise ValueError('odd polyline coordinate count')
            pts=list(zip(coords[::2],coords[1::2]))
        elif k=='line':
            pts=[(float(e.get('x'+j,0)),float(e.get('y'+j,0))) for j in '12']
        elif k=='rect' and e.get('fill')!='none' and e.get('opacity')!='0':
            x,y,w,h=[float(e.get(a,0)) for a in ('x','y','width','height')]
            boxes.append((i,x,y,x+w,y+h))
            continue
        else:continue
        for (x,y),(u,v) in zip(pts,pts[1:]):
            if x==u:lines.append((i,'V',x,min(y,v),max(y,v)))
            elif y==v:lines.append((i,'H',y,min(x,u),max(x,u)))
            else:warnings.append(['diagonal not tested',i])
    for (i,d,c,a,b),(j,D,C,A,B) in combinations(lines,2):
        overlap=min(b,B)-max(a,A)
        if i!=j and d==D and abs(c-C)<1 and overlap>2:
            warnings.append(['coincident',i,j,d,c,max(a,A),min(b,B)])
    for i,d,c,a,b in lines:
        for j,x,y,u,v in boxes:
            if i>=j:continue
            if d=='V':x,y,u,v=y,x,v,u
            lo,hi=max(a,x),min(b,u)
            if y<c<v and hi-lo>2:warnings.append(['possible mask',i,j,d,c,lo,hi])
    return dict(segments=len(lines),warnings=warnings,scope='line and polyline centerlines only, direct rect fills; verify actual rendering')
if __name__=='__main__':
    result=scan(sys.argv[1])
    print(json.dumps(result))
    if not result['segments'] or result['warnings']:raise SystemExit(1)
