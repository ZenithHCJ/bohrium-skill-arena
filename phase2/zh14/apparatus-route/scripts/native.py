"""Shared font embedding and checks for custom one-page diagrams."""
from pathlib import Path
import xml.etree.ElementTree as ET
import sys,json
import pymupdf as pdf

def embed(page,text,bold=False):
    for key,name in [('Strong','hebo') if bold else ('Body','helv'),('World','cjk')]:
        face=pdf.Font(name)
        if all(face.has_glyph(ord(ch)) for ch in text):
            page.insert_font(fontname=key,fontbuffer=face.buffer)
            return key,face
    raise ValueError('Missing glyph in '+text)

def inspect(folder,scale=2,branches=None):
    f=Path(folder)
    def ensure(ok,message):
        if not ok:raise ValueError(message)
    svg=ET.parse(f/'figure.svg')
    ensure(any((e.text or '').strip() for e in svg.findall('.//{*}text')),'Expected live SVG text')
    mx=ET.parse(f/'figure.drawio')
    cells=list(mx.iter('mxCell'))
    vertices={c.get('id') for c in cells if c.get('vertex')=='1'}
    links=[c for c in cells if c.get('edge')=='1']
    ensure(vertices and links,'Expected uncompressed native diagram')
    ensure(len({c.get('id') for c in cells})==len(cells),'Duplicate cells')
    for e in links:
        ensure(all(e.get(k) in vertices for k in ['source','target']),'Loose connector '+str(e.get('id')))
    if branches:
        expected=json.loads(Path(branches).read_text('utf-8-sig'))
        ensure(isinstance(expected,dict) and expected,'Supply reviewed branch targets')
        for k,targets in expected.items():
            actual={e.get('target') for e in links if e.get('source')==k}
            ensure(k in vertices and isinstance(targets,list) and set(targets)==actual,
                   'Check outcomes '+k+' expected '+str(targets)+' got '+str(sorted(actual)))
    with pdf.open(f/'figure.pdf') as doc:
        ensure(len(doc)==1 and doc[0].get_drawings(),'Expected one vector page')
        fonts=doc[0].get_fonts()
        ensure(fonts and all(doc.extract_font(row[0])[3] for row in fonts),'Unembedded PDF font')
        ensure(chr(65533) not in doc[0].get_text(),'Replacement glyph')
        scale=float(scale)
        ensure(scale>0 and doc[0].rect.get_area()*scale*scale<60000000,'Check raster size')
        ensure(doc[0].get_pixmap(matrix=pdf.Matrix(scale,scale)).digest==pdf.Pixmap(str(f/'figure.png')).digest,'PNG must be the PDF render')
    return dict(vertices=len(vertices),links=len(links),fonts=len(fonts))
if __name__=='__main__':print(inspect(*sys.argv[1:]))
