"""Inspect vector exports, font resources, previews and optional source mappings."""
from pathlib import Path
import json, sys, xml.etree.ElementTree as ET
import pymupdf
import re
from PIL import Image, ImageChops


def require(ok, message):
    if not ok:
        raise ValueError(message)


def page_warnings(page):
    """Report likely colliding text blocks and text at the trim edge in PDF points."""
    warnings=[]
    spans=[]
    for block in page.get_text('dict', flags=0)['blocks']:
        for line in block.get('lines', []):
            for span in line['spans']:
                word=span['text'].strip()
                if not word:
                    continue
                box=pymupdf.Rect(span['bbox'])
                if not page.rect.contains(box) or min(box.x0,box.y0,page.rect.width-box.x1,page.rect.height-box.y1)<1:
                    warnings.append(['trim',word])
                for other, name in spans:
                    common=(box & other).get_area()
                    if common>0.22*min(box.get_area(),other.get_area()):
                        warnings.append(['overlap',name,word])
                spans.append((box,word))
    if not spans:
        warnings.append(['no extractable text'])
    return warnings


def normalized_svg(folder):
    # Ignore exporter dates but retain non-text path, transform and marker changes.
    root=ET.parse(folder/'figure.svg').getroot()
    for item in root.findall('.//{*}metadata'):
        item.clear()
    for item in root.findall('.//{*}text'):
        for sub in item.iter():
            sub.text=None
            sub.tail=None
    return ET.tostring(root)


def check_mapping(folder, archive):
    """Check a custom ledger using object IDs verbatim or via explicit drawio_id."""
    import check_export
    model=json.loads((folder/'evidence.json').read_text(encoding='utf-8-sig'))
    count=check_export.verify_sources(model,archive)
    cells={c.get('id'):c for c in ET.parse(folder/'figure.drawio').iter('mxCell')}
    nodes={}
    used=set()
    for category in ('nodes','edges'):
        for item in model[category]:
            key=item['id']
            cid=item.get('drawio_id',key)
            require(cid in cells and cid not in used, f'Missing or reused drawing ID {cid}')
            used.add(cid)
            cell=cells[cid]
            if category=='nodes':
                require(key not in nodes and cell.get('vertex')=='1',f'Invalid entity {key}')
                nodes[key]=cid
            else:
                require(cell.get('edge')=='1' and item['from'] in nodes and item['to'] in nodes
                        and cell.get('source')==nodes[item['from']]
                        and cell.get('target')==nodes[item['to']],f'Check direction of {key}')
    extra=[c.get('id') for c in cells.values() if c.get('edge')=='1' and c.get('id') not in used]
    return dict(verified_source_records=count, mapped_objects=len(used), review_unmapped_links=extra)


def inspect(root, base=None):
    path = Path(root)
    def load(folder):
        svg = ET.parse(folder/'figure.svg')
        ids = [e.get('id') for e in svg.iter() if e.get('id')]
        require(len(ids)==len(set(ids)), 'Duplicate SVG IDs')
        def scan(e,hidden=False):
            if e.tag.split('}')[-1] in ('defs','metadata','clipPath','mask','symbol'):
                return
            css=re.sub(r'\s+','',e.get('style','')).lower()
            hidden=hidden or e.get('display')=='none' or e.get('visibility')=='hidden' or bool(
                re.fullmatch(r'0(?:\.0+)?',e.get('opacity','')) or
                re.search(r'(?:^|;)(?:display:none|visibility:hidden|opacity:0(?:\.0+)?)(?:;|$)',css))
            if hidden and e.tag.split('}')[-1] in ('path','text','line','polyline','polygon','use','rect'):
                raise ValueError('Hidden SVG content. Review layer visibility')
            for child in e:
                scan(child,hidden)
        scan(svg.getroot())
        labels = [''.join(t.itertext()).strip() for t in svg.findall('.//{*}text')]
        cells = ET.parse(folder/'figure.drawio').findall('.//mxCell')
        require(not any(c.get('visible')=='0' or re.search(r'(?:^|;)opacity=0(?:;|$)',c.get('style',''))
                        for c in cells),'Hidden draw.io cell. Review layer visibility')
        vertices = {c.get('id') for c in cells if c.get('vertex') == '1'}
        edges = [c for c in cells if c.get('edge') == '1']
        require(any(labels) and vertices and edges, 'Missing live text, vertices or links')
        missing = [c.get('id') for c in edges if not {c.get('source'),c.get('target')} <= vertices]
        require(not missing, f'Unbound links (use anchors for legend samples): {missing}')
        require(len({c.get('id') for c in cells}) == len(cells), 'Duplicate draw.io IDs')
        geometry = {c.get('id'): (c.get('source'),c.get('target'),c.get('style'),
                    ET.tostring(c.find('mxGeometry')).strip()) for c in cells if c.find('mxGeometry') is not None}
        return labels,geometry,len(edges)
    labels,geometry,count = load(path)
    with pymupdf.open(path/'figure.pdf') as doc:
        require(len(doc)==1, 'Expected one PDF page')
        page=doc[0]
        page.get_pixmap()
        warnings=page_warnings(page)
        fonts=sorted({f[3] for f in page.get_fonts() if not doc.extract_font(f[0])[3]})
        page_width,page_height=page.rect.width,page.rect.height
        preview=page.get_pixmap(matrix=pymupdf.Matrix(0.5,0.5),alpha=False)
        thumb=Image.frombytes('RGB',(preview.width,preview.height),preview.samples)
        words=''.join(page.get_text().split())
    with Image.open(path/'figure.png') as im:
        pixels=im.convert('RGB')
        require(im.format=='PNG' and any(a!=b for a,b in pixels.getextrema()), 'Blank or invalid PNG')
    require(abs(pixels.width*page_height-pixels.height*page_width)<=page_width+page_height,'PDF and PNG aspect ratios differ')
    from PIL import ImageStat
    dims=(max(1,thumb.width//5),max(1,thumb.height//5))
    delta=ImageChops.difference(thumb.resize(dims),pixels.resize(dims))
    error=max(ImageStat.Stat(delta).mean)
    if error>5 or max(hi for _,hi in delta.getextrema())>105:
        warnings.append(['Inspect PDF and PNG mismatch',round(error,3)])
    report=dict(pdf_warnings=warnings,unembedded_fonts=fonts,live_labels=len(labels),links=count,size=pixels.size,
                check_pdf_text=[t for t in labels if ''.join(t.split()) not in words])
    if base:
        previous,old,_=load(Path(base))
        report['svg_structure_changed']=normalized_svg(path)!=normalized_svg(Path(base))
        if report['svg_structure_changed']:
            report['review_svg']='Compare coordinates and styling, including text alignment'
        require(geometry==old, 'draw.io geometry, style or endpoints changed')
        with Image.open(Path(base)/'figure.png') as ref:
            require(pixels.size==ref.size, 'PNG dimensions changed')
            report['changed_box']=ImageChops.difference(ref.convert('RGB'),pixels).getbbox()
        require(len(previous)==len(labels),'SVG label count changed')
        report['label_changes']=[(a,b) for a,b in zip(previous,labels) if a!=b]
    return report


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('original',type=Path,nargs='?')
    parser.add_argument('--archive',type=Path)
    args=parser.parse_args()
    report=inspect(args.output,args.original)
    if args.archive:
        report.update(check_mapping(args.output,args.archive))
    print(json.dumps(report,ensure_ascii=False))
