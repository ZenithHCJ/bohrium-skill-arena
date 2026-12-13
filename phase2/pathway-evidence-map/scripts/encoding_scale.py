"""Explicit numeric encodings for the panels renderer."""
from decimal import Decimal, ROUND_HALF_UP
import re


def scale(value, low, high, colors, missing='#D5D9DF'):
    if len(colors)<2 or not all(re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in [*colors,missing]):
        raise ValueError('Use two or more equally spaced RGB anchors and one NA color')
    lo,hi=Decimal(str(low)),Decimal(str(high))
    if not lo.is_finite() or not hi.is_finite() or hi<=lo:
        raise ValueError('Invalid domain')
    if value is None:
        return missing
    v=Decimal(str(value))
    if not v.is_finite() or not lo<=v<=hi:
        raise ValueError('Value outside declared domain')
    pos=(v-lo)*(len(colors)-1)/(hi-lo)
    i=min(int(pos),len(colors)-2)
    def mix(k):
        a,b=(int(c[k:k+2],16) for c in colors[i:i+2])
        return int((a+(b-a)*(pos-i)).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    return '#'+''.join(f'{mix(k):02X}' for k in (1,3,5))


def swatch(key,line,title,value,unit,x,y,width,domain,colors,missing='#D5D9DF',detail='',**fields):
    import panels as p
    color=scale(value,*domain,colors,missing)
    label='NA' if value is None else str(value)+unit
    text=title+'\n'+label+('\n'+detail if detail else '')
    rgb=[int(color[k:k+2],16)/255 for k in (1,3,5)]
    lum=sum(w*(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c,w in zip(rgb,(.2126,.7152,.0722)))
    ink='#000000' if lum>.179 else '#FFFFFF'
    p.elem(key,x,y,width,100,text,color,'#556070',17,1,ink)
    p.m['nodes'].append(dict(**p.record(key,line),type='measurement',display_label=text,
                            value=value,unit=unit,domain=domain,colors=colors,missing=missing,fill=color,**fields))
    return color

def verify_cards(folder):
    """Verify panels.swatch output against evidence, including the card interior."""
    from pathlib import Path
    import json
    import xml.etree.ElementTree as ET
    from PIL import Image
    folder=Path(folder)
    cards=[n for n in json.loads((folder/'evidence.json').read_text(encoding='utf8'))['nodes']
           if n.get('type')=='measurement']
    if not cards:
        raise ValueError('No measurement cards')
    svg=ET.parse(folder/'figure.svg').getroot()
    _,_,width,height=map(float,svg.get('viewBox').split())
    groups={g.get('id'):g for g in svg.iter() if g.get('id')}
    cells={c.get('id'):c for c in ET.parse(folder/'figure.drawio').iter('mxCell')}
    im=Image.open(folder/'figure.png')
    im.load()
    verified={}
    for card in cards:
        key=card['id']
        color=scale(card['value'],*card['domain'],card['colors'],card['missing']).upper()
        if card['fill'].upper()!=color or key in verified:
            raise ValueError('Check measurement ID or fill '+key)
        swatch=groups[key].find('{*}path').get('style','').replace(' ','').upper().split(';')
        cell=cells[key]
        if 'FILL:'+color not in swatch or 'FILLCOLOR='+color not in cell.get('style','').upper().split(';'):
            raise ValueError('Vector color mismatch '+key)
        expected='NA' if card['value'] is None else str(card['value'])+card['unit']
        texts=[''.join(t.itertext()) for t in groups[key+'-label'].iter() if t.tag.endswith('}text')]
        if expected not in texts or expected not in cell.get('value','').splitlines():
            raise ValueError('Value or units mismatch '+key)
        box=cell.find('mxGeometry')
        x,y,w,h=[float(box.get(a)) for a in ('x','y','width','height')]
        crop=im.crop((round((x+5)*im.width/width),round((y+5)*im.height/height),
                      round((x+w-5)*im.width/width),round((y+h-5)*im.height/height)))
        crop=crop.convert("RGB")
        target=tuple(bytes.fromhex(color[1:]))
        count=sum(crop.getpixel((a,b))==target for a in range(crop.width) for b in range(crop.height))
        if count<crop.width*crop.height*.5:
            raise ValueError('Raster color mismatch '+key)
        verified[key]=color
    return verified


if __name__=='__main__':
    import sys
    print(verify_cards(sys.argv[1]))
