import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon
from pathlib import Path
import xml.etree.ElementTree as et, json, hashlib
from matplotlib.font_manager import FontProperties, findfont
from PIL import ImageFont, Image
plt.rcParams.update({'svg.fonttype': 'none', 'pdf.fonttype': 42, 'svg.hashsalt': 'map', 'font.family': 'DejaVu Sans'})
W = 1200
ink = '#152D45'
blue = '#205885'
green = '#007566'
red = '#AC3C37'
gray = '#4E6276'
purple = '#68439E'
pal = {'a': ('#E1F4ED', green), 'b': ('#E7F1FC', blue), 'g': ('#FFFFFF', ink), 'i': ('#FFF0EA', red), 'q': ('#F4ECFF', purple), 'n': ('#F0F4F7', gray)}
fonts = [ImageFont.truetype(findfont(FontProperties(weight=w)), 100) for w in ['normal', 'bold']]

def start(case, title, sub, h, source, output, rename=None, reviewed=False):
    global ax, fig, out, m, root, geo, count, H, lines, cond
    if reviewed is not True:
        raise ValueError('Review evidence before rendering')
    H = h
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    sources=[]
    paths=source if isinstance(source,dict) else {'S':source}
    for name,path in paths.items():
        f=Path(path)
        raw=f.read_bytes()
        content=raw.decode('utf-8-sig')
        rows=content.splitlines()
        if not rows or not rows[0].strip() or not name or any(s['file']==f.name for s in sources):
            raise ValueError('Missing citation or repeated file name')
        sources.append(dict(id=name,file=f.name,format='text-lines',sha256=hashlib.sha256(raw).hexdigest(),citation=rows[0],text=content))
    if not sources:
        raise ValueError('Missing sources')
    lines=sources[0]['text'].splitlines()
    m=dict(case_id=str(case),title=title,sources=sources,nodes=[],edges=[],zones=[],edit_history=[])
    if rename:
        key, old, new = rename
        if not new.strip() or old == new:
            raise ValueError('Check rename')
        m['edit_history'] = [dict(id=key, field='display_label', before=old, after=new)]
    geo = {}
    count = 0
    cond = ''
    fig = plt.figure(figsize=(W / 72, H / 72))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, W), ylim=(H, 0))
    ax.axis('off')
    root = et.Element('mxfile')
    rt = et.SubElement(et.SubElement(et.SubElement(root, 'diagram', name='Figure'), 'mxGraphModel', pageWidth=str(W), pageHeight=str(H), grid='0'), 'root')
    et.SubElement(rt, 'mxCell', id='0')
    for layer in ('Panels','Entities','Relations','Labels'):
        et.SubElement(rt,'mxCell',id=layer,parent='0',value=layer)
    globals()['rt'] = rt
    label(34, 40, title, 32, 1, ink, 'left')
    label(35, 81, sub, 19, 0, gray, 'left')
    label(1165, 40, str(case) if len(lines[0].split()[0])>18 else lines[0].split()[0], 17, 1, blue, 'right')

def uid():
    global count
    count += 1
    return 'item' + str(count)

def vertex(k, x, y, w, h, s, sty):
    if k in geo:
        raise ValueError('Duplicate ' + k)
    geo[k] = [x - w / 2, y - h / 2, w, h]
    c = et.SubElement(rt, 'mxCell', id=k, vertex='1', value=s, parent='1', style=sty)
    et.SubElement(c, 'mxGeometry', x=str(x - w / 2), y=str(y - h / 2), width=str(w), height=str(h), **{'as': 'geometry'})

def elem(k, x, y, w, h, s='', fc='none', ec='none', fs=20, b=1, col=ink, r=10, align='center', dash=False):
    if fc != 'none':
        a = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f'round,pad=0,rounding_size={r}', edgecolor=ec, facecolor=fc, lw=2, ls=(0, (4, 3)) if dash else '-', zorder=2, gid=k)
        ax.add_patch(a)
    if s:
        length = max((fonts[b].getlength(t) * fs / 100 for t in s.splitlines()))
        if length > w - 6 or len(s.splitlines()) * fs * 1.17 > h:
            raise ValueError('Increase box size ' + k + ' ' + s)
        ax.text(x + dict(left=-w / 2, right=w / 2, center=0)[align], y, s, fontsize=fs, weight=['normal', 'bold'][b], color=col, ha=align, va='center', zorder=5, gid=k + '-label' if fc != 'none' else k)
    vertex(k, x, y, w, h, s, f'rounded={int(bool(r))};arcSize=12;whiteSpace=wrap;html=0;fillColor={fc};strokeColor={ec};strokeWidth=2;fontColor={col};fontFamily=DejaVu Sans;fontSize={fs};fontStyle={b};align={align};spacing=0;dashed={int(dash)};')

def label(x, y, s, size=17, b=0, col=gray, align='center', k=None):
    w = round(max((fonts[b].getlength(t) for t in s.splitlines())) * size / 100) + 12
    elem(k or uid(), x + dict(left=w / 2, right=-w / 2, center=0)[align], y, w, size * 1.35 * len(s.splitlines()), s, fs=size, b=b, col=col, align=align)

def panel(k, l, t, w, h, title):
    global cond
    cond = k
    m['zones'].append(dict(id=k, role='layout', label=title))
    elem(k, l + w / 2, t + h / 2, w, h, fc='#F6F9FC', r=16)
    label(l + 22, t + 32, title, 21, 1, blue, 'left')

def cite(source,section,quote=None,panel=''):
    src=next((s for s in m['sources'] if s['id']==source),None)
    if src is None:
        raise ValueError('Unknown source '+str(source))
    rows=src['text'].splitlines()
    if not 1<=section<=len(rows):
        raise ValueError('Invalid section')
    text=rows[section-1]
    excerpt=text if quote is None else quote
    if not excerpt.strip() or excerpt not in text:
        raise ValueError('Check quotation')
    return dict(source=source,locator=f"{src['file']} line {section} {panel}".strip(),section=section,quote=excerpt)


def record(k,line):
    if isinstance(line,dict):
        ref=cite(line['source'],line['section'],line['quote'])
        ref['locator']=line['locator']
    else:
        if not isinstance(line,int) or line<1:
            raise ValueError('Pass cite(...) or a positive passage index')
        ref=cite(m['sources'][0]['id'],line+1)
    return dict(id=k,zone=cond,reviewed=True,evidence=ref)

def n(k, line, s, x, y, w, h=58, p='b', ty='protein', identity=None, fs=20, **extra):
    names = [s]
    if m['edit_history'] and k == m['edit_history'][0]['id']:
        change = m['edit_history'][0]
        if s != change['before']:
            raise ValueError('Stale label')
        s = change['after']
        names.append(s)
    m['nodes'].append(dict(**record(k, line), display_label=s, labels=names, type=ty, identity=identity or k, **extra))
    m['nodes'][-1]['fill']=pal[p][0]
    elem(k, x, y, w, h, s, *pal[p], fs, 1, pal[p][1], 0 if ty == 'gene' else 12, dash=p == 'q')

def port(k, side):
    x, y, w, h = geo[k]
    u, v = {'T': (0.5, 0), 'B': (0.5, 1), 'L': (0, 0.5), 'R': (1, 0.5)}[side] if isinstance(side, str) else side
    return ((x + u * w, y + v * h), u, v)

def e(k, line, a, b, act, kind='activation', s='B', t='T', via=(), q=False):
    if line:
        from relations import check_action
        check_action(kind,act)
        if kind not in ('activation','inhibition','binding','sequence','transport','release','retention','modification','effect'):
            raise ValueError('Unknown relation '+kind)
        m['edges'].append(dict(**record(k, line), **{'from': a, 'to': b}, action=act, kind=kind, certainty='proposed' if q else 'supported'))
    p, u, v = port(a, s)
    z, U, V = port(b, t)
    pts = [p, *via, z]
    if line:
        m['edges'][-1]['route'] = pts
    col = purple if q else dict(effect=ink, activation=green, inhibition=red, binding=ink, sequence=gray, transport=blue, release=blue, retention=purple, modification=purple)[kind]
    end = dict(effect='block', activation='block', inhibition='ERmandOne', binding='none', sequence='open', transport='open', release='block', retention='block', modification='diamond')[kind]
    arrow = 'none' if kind == 'inhibition' else end
    sty = f'edgeStyle=none;rounded=0;strokeColor={col};strokeWidth=3;endArrow={arrow};endSize=12;exitX={u};exitY={v};entryX={U};entryY={V};exitPerimeter=0;entryPerimeter=0;dashed={int(q)};'
    c = et.SubElement(rt, 'mxCell', id=k, parent='1', edge='1', source=a, target=b, style=sty)
    g = et.SubElement(c, 'mxGeometry', relative='1', **{'as': 'geometry'})
    if via:
        ar = et.SubElement(g, 'Array', **{'as': 'points'})
        for x, y in via:
            et.SubElement(ar, 'mxPoint', x=str(x), y=str(y))
    for (x, y), (X, Y) in zip(pts, pts[1:]):
        if not (abs(x - X) < 0.01) != (abs(y - Y) < 0.01):
            raise ValueError('Check bend points ' + k + str(pts))
    import math
    x, y = z
    dx = x - pts[-2][0]
    dy = y - pts[-2][1]
    d = math.hypot(dx, dy)
    if kind!='binding' and d < 19:raise ValueError('Allow space for marker '+k)
    dx /= d
    dy /= d
    if kind == 'inhibition':
        bw, bh = (3, 22) if dx else (22, 3)
        bar = et.SubElement(rt, 'mxCell', id=k + '-bar', parent=k, vertex='1', connectable='0', style='fillColor=' + col + ';strokeColor=none;movable=0;')
        g = et.SubElement(bar, 'mxGeometry', x='1', y='0', relative='1', width=str(bw), height=str(bh), **{'as': 'geometry'})
        et.SubElement(g, 'mxPoint', x=str(-bw / 2 - 2 * dx), y=str(-bh / 2 - 2 * dy), **{'as': 'offset'})

    def pt(l, r):
        return (x - dx * l + dy * r, y - dy * l - dx * r)
    ax.plot(*zip(*pts[:-1], pt(2 if kind != 'binding' else 0, 0)), lw=3, color=col, zorder=3, ls=(0, (4, 3)) if q else '-', gid=k, solid_capstyle='butt')
    if end == 'diamond':
        ax.add_patch(Polygon([z, pt(9, 6), pt(18, 0), pt(9, -6)], fc=col, zorder=4, gid=k+'-tip'))
    if end == 'block':
        ax.add_patch(Polygon([z, pt(15, 8), pt(15, -8)], fc=col, zorder=4, gid=k+'-tip'))
    if end in ['open', 'ERmandOne']:
        ax.plot(*zip(*([pt(13, 7), z, pt(13, -7)] if end == 'open' else [pt(2, 11), pt(2, -11)])), lw=3.5, color=col, zorder=4, gid=k+'-tip')

def legend(y, items):
    for j, (kind, txt) in enumerate(items):
        x = 43 + j * 1130 / len(items)
        k = uid()
        for i in range(2):
            vertex(k + '-anchor-' + str(i), x + 52 * i, y, 1, 1, '', 'fillColor=none;strokeColor=none;')
        e(k, 0, k + '-anchor-0', k + '-anchor-1', '', kind.strip('?'), 'R', 'L', q='?' in kind)
        label(x + 63, y, txt, 17, 0, ink, 'left')

def finish(dpi=180):
    if type(dpi) is not int or dpi<1:
        raise ValueError('Specify a positive integer DPI')
    m['export']={'dpi':dpi,'width_pt':W,'height_pt':H}
    if m['edit_history'] and (not any((x['id'] == m['edit_history'][0]['id'] for x in m['nodes']))):
        raise ValueError('Missing edit target')
    seen=set()
    entities={n['id'] for n in m['nodes']}
    zones={z['id'] for z in m['zones']}
    for cell in rt.findall('mxCell'):
        key=cell.get('id')
        if key in seen:
            raise ValueError('Duplicate draw.io ID '+key)
        seen.add(key)
        if cell.get('parent')=='1':
            layer='Panels' if key in zones else 'Entities' if key in entities else 'Relations' if cell.get('edge') else 'Labels'
            cell.set('parent',layer)
    for ext in ['svg', 'pdf', 'png']:
        fig.savefig(out / ('figure.' + ext), dpi=dpi, metadata={'png': dict(Software=None), 'pdf': dict(Creator=None, Producer=None, CreationDate=None), 'svg': dict(Creator=None, Date=None)}[ext])
    plt.close(fig)
    fig.clear()
    et.ElementTree(root).write(out / 'figure.drawio', encoding='utf-8', xml_declaration=True)
    m['export']['preview_sha256']={ext:hashlib.sha256((out/('figure.'+ext)).read_bytes()).hexdigest()
                                  for ext in ('png','pdf')}
    for name, data in [('evidence', m), ('layout', geo)]:
        (out / (name + '.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    from relations import verify
    verify(out)
    if m['edges']:
        from preflight import inspect
        report=inspect(out)
        for key in ('pdf_warnings','unembedded_fonts','check_pdf_text'):
            if report[key]:
                print('Review',key,report[key])
