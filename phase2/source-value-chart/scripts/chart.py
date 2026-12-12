"""Deterministic source-value charts. Python 3.10+, matplotlib >=3.7."""
import argparse
import hashlib
import json
import math
from pathlib import Path

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def source_rows(path, spec):
    """Preserve the original CSV and identify records including multiline fields."""
    import csv
    path = Path(path)
    if path.suffix.lower() != '.csv':
        return json.loads(path.read_text(encoding='utf-8-sig'))
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        if not names or len(names) != len(set(names)) or not all(names):
            raise ValueError('Missing or duplicate CSV headers')
        for key in ('x','y','series','error'):
            if spec.get(key) and spec[key] not in names:
                raise ValueError(f"Missing column {spec[key]!r} for {key}. Check mapping against {names}")
        for index, raw in enumerate(reader, 1):
            if None in raw or None in raw.values():
                raise ValueError(f'Ragged CSV record {index}')
            values = dict(raw)
            for key in ('y', 'error', 'x'):
                if key not in spec or (key == 'x' and spec['kind'] == 'bar'):
                    continue
                field = spec[key]
                try:
                    values[field] = float(raw[field])
                    if not math.isfinite(values[field]):
                        raise ValueError
                except ValueError as exc:
                    raise ValueError(f"CSV record {index}, column {field!r}: expected a finite number. Check missing values and units") from exc
            rows.append({'id': str(index), 'source': f'{path.name} record {index}', 'values': values})
    return {'rows': rows}

STYLE = {'colors','font','font_size','size_inches','dpi','transparent','rotation','line_width','marker_size'}

def restyle(previous, patch_file, out):
    previous = Path(previous)
    prior = json.loads((previous/'provenance.json').read_text(encoding='utf8'))
    data = previous/prior['input_file']
    if data.resolve().parent != previous.resolve() or data.suffix.lower() not in ('.csv','.json'):
        raise ValueError('Invalid input reference')
    original = previous/'spec.json'
    if sha(data) != prior['data_sha256'] or sha(original) != prior['spec_sha256']:
        raise ValueError('Original data or specification changed')
    if Path(out).exists() and any(Path(out).iterdir()):
        raise ValueError('Edit into a fresh directory')
    spec = json.loads(original.read_text(encoding='utf-8-sig'))
    patch = json.loads(Path(patch_file).read_text(encoding='utf8'))
    if not isinstance(patch, dict) or not patch or patch.keys() - STYLE:
        raise ValueError('Style edits cannot change fields, units, scales or observations')
    if spec['kind']=='bar' and {'marker_size','line_width'} & patch.keys():
        raise ValueError('Bar charts do not use marker size or line width')
    if spec['kind']=='scatter' and 'line_width' in patch:
        raise ValueError('Scatter markers have no connecting line')
    if spec['kind']!='bar' and 'rotation' in patch:
        raise ValueError('Rotation is only supported for bar categories')
    if 'font' in patch and spec.get('font_file'):
        raise ValueError('Font file overrides font family')
    changes = {k: {'before':spec.get(k), 'after':v} for k,v in patch.items() if spec.get(k)!=v}
    if not changes:
        raise ValueError('No style change requested')
    Path(out).mkdir(parents=True, exist_ok=True)
    revised = Path(out)/'spec.json'
    revised.write_text(json.dumps({**spec, **patch},ensure_ascii=False,indent=2),encoding='utf8')
    result = build(data, revised, out)
    for key in ('data_sha256','mapping','artist_checks'):
        if result[key] != prior[key]:
            raise ValueError('Scientific mapping changed during style edit')
    report = dict(changes=changes,original_spec_sha256=prior['spec_sha256'],
                  revised_spec_sha256=result['spec_sha256'],unchanged_data_sha256=result['data_sha256'])
    (Path(out)/'changes.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    return result

def prepare(data, spec):
    rows = data['rows']
    if not rows or not isinstance(rows, list):
        raise ValueError('No source rows')
    kind = spec['kind']
    if kind not in ('bar', 'line', 'scatter'):
        raise ValueError('Unsupported helper chart; use a dedicated source-bound implementation')
    for key in ('xlabel', 'ylabel'):
        if not isinstance(spec.get(key), str) or not spec[key].strip():
            raise ValueError('Explicit axis labels and units required')
    if bool(spec.get('error')) != bool(str(spec.get('error_meaning') or '').strip()):
        raise ValueError('Error bars need a source-defined meaning')
    groups = {}
    ids = set()
    mapped = []
    for i, row in enumerate(rows):
        rid = str(row['id'])
        if row['id'] is None or rid in ids or not rid.strip() or not str(row.get('source') or '').strip():
            raise ValueError('Unique row ID and source locator required')
        ids.add(rid)
        fields = row.get('values', row)
        x, y = fields[spec['x']], fields[spec['y']]
        if isinstance(y, bool) or not isinstance(y, (int, float)) or not math.isfinite(y):
            raise ValueError('Non-finite or nonnumeric y; do not silently discard rows')
        if kind == 'bar':
            if not isinstance(x, str) or not x.strip():
                raise ValueError('Bar x must be a nonempty category label')
        elif isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError('Numeric x required')
        err = fields.get(spec['error']) if spec.get('error') else None
        if spec.get('error') and (isinstance(err, bool) or not isinstance(err, (int, float)) or not math.isfinite(err) or err < 0):
            raise ValueError('Invalid error magnitude')
        if spec.get('yscale', 'linear') == 'log' and (kind == 'bar' or y <= 0 or (err is not None and y-err <= 0)):
            raise ValueError('Log axis invalid for bars, nonpositive values or error bounds')
        series = str(fields[spec['series']]) if spec.get('series') else spec.get('series_label', spec['y'])
        if not series.strip() or series.startswith('_') or (spec.get('series') and fields[spec['series']] is None):
            raise ValueError('Missing or hidden legend label')
        item = {'row_id': rid, 'source': row['source'], 'x': x, 'y': y, 'error': err,
                'series': series, 'source_index': i, 'fields': {'x': spec['x'], 'y': spec['y'], 'error': spec.get('error')}}
        groups.setdefault(series, []).append(item)
        mapped.append(item)
    if spec.get('yscale', 'linear') not in ('linear', 'log'):
        raise ValueError('Unsupported scale')
    for series, items in groups.items():
        if kind == 'bar' and len({m['x'] for m in items}) != len(items):
            raise ValueError('Duplicate category in series; aggregation must be explicit upstream')
    if 'ylim' in spec:
        lo, hi = spec['ylim']
        if not math.isfinite(lo) or not math.isfinite(hi) or lo >= hi:
            raise ValueError('Invalid limits')
        if spec.get('yscale') == 'log' and lo <= 0:
            raise ValueError('Log axis needs positive limits')
        if kind == 'bar' and not lo <= 0 <= hi:
            raise ValueError('Bars must include zero baseline')
        if any(m['y']-(m['error'] or 0) < lo or m['y']+(m['error'] or 0) > hi for m in mapped):
            raise ValueError('Limits clip data or error bars')
    return groups, mapped

def inspect_layout(fig, ax, legend, spec):
    """Measure rendered text in display coordinates, preserving explicit angles."""
    from matplotlib.transforms import Bbox
    auto = spec['kind'] == 'bar' and 'rotation' not in spec
    rotations = [0, 30, 45, 60, 90] if auto else [spec.get('rotation', 0)]
    for angle in rotations:
        if auto:
            ax.tick_params(axis='x', labelrotation=angle)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        bounds = fig.bbox.padded(0.5)
        ticks = []
        for axis in (ax.xaxis,ax.yaxis):
            lo,hi = sorted(axis.get_view_interval())
            ticks.extend(t.label1 for t in axis.get_major_ticks()+axis.get_minor_ticks()
                         if lo <= t.get_loc() <= hi)
        labels = [t for t in [*ticks,ax.xaxis.label,ax.yaxis.label,ax.title,
                  ax.xaxis.offsetText,ax.yaxis.offsetText,legend.get_title(),
                  *legend.get_texts(),*fig.texts] if t.get_visible() and t.get_text().strip()]
        boxes = [t.get_window_extent(renderer) for t in labels]
        outside = any(not bounds.contains(*corner) for box in boxes for corner in box.get_points())
        if outside:
            problem = 'Text extends outside the canvas'
            continue
        if ax.bbox.height < 0.25*fig.bbox.height or ax.bbox.width < 0.25*fig.bbox.width:
            problem = 'Insufficient plotting area'
            continue
        if any(min(inter.width,inter.height)>0.5
               for i,a in enumerate(boxes) for b in boxes[i+1:]
               if (inter:=Bbox.intersection(a,b)) is not None):
            problem = 'Overlapping text'
            continue
        if ax.bbox.overlaps(legend.get_window_extent(renderer)):
            problem = 'Legend covers plotting area'
            continue
        return dict(rotation=angle, checked_labels=len(labels), renderer='Agg',
                    canvas_px=[int(fig.bbox.width),int(fig.bbox.height)])
    raise ValueError(problem + ': increase size_inches, shorten approved labels or adjust font/rotation')


def build(data_path, spec_path, out):
    import warnings
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8-sig'))
    data = source_rows(data_path, spec)
    groups, mapping = prepare(data, spec)
    for key in ('marker_size','line_width','font_size'):
        v = spec.get(key,1)
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0:
            raise ValueError(f'{key} must be positive and finite')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    font = spec.get('font', 'DejaVu Sans')
    if spec.get('font_file'):
        font_manager.fontManager.addfont(spec['font_file'])
        font = font_manager.FontProperties(fname=spec['font_file']).get_name()
    font_manager.findfont(font_manager.FontProperties(family=font), fallback_to_default=False)
    plt.rcParams.update({'figure.facecolor':'white','axes.facecolor':'white','svg.fonttype': 'none', 'pdf.fonttype': 42, 'font.family': font,
                         'font.size': spec.get('font_size', 10), 'axes.spines.top': False,
                         'axes.spines.right': False, 'svg.hashsalt': 'source-value-chart'})
    fig, ax = plt.subplots(figsize=spec.get('size_inches', [6.4, 4.2]), layout='constrained')
    try:
        categories = list(dict.fromkeys(m['x'] for m in mapping)) if spec['kind']=='bar' else []
        palette = spec.get('colors', ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00', '#56B4E9'])
        if not isinstance(palette,list) or len(palette) < len(groups):
            raise ValueError('Insufficient distinct series colors; supply an explicit palette')
        from matplotlib.colors import to_rgba, to_hex
        rgba = [to_rgba(c) for c in palette[:len(groups)]]
        if len({to_hex(c) for c in rgba}) != len(groups) or any(c[3] != 1 for c in rgba):
            raise ValueError('Use distinct opaque series colors')
        if not spec.get('transparent',False) and any(to_hex(c)=='#ffffff' for c in rgba):
            raise ValueError('White series invisible on white canvas')
        if spec.get('order','source') not in ('source','x'):
            raise ValueError('Choose source or x order')
        checks = []
        for j, (series, items) in enumerate(groups.items()):
            color = palette[j]
            if spec['kind'] == 'line' and spec.get('order') == 'x':
                items = sorted(items, key=lambda m:m['x'])
            xs = [m['x'] for m in items]
            ys = [m['y'] for m in items]
            errors = [m['error'] for m in items] if spec.get('error') else None
            if spec['kind'] == 'bar':
                width = .8/len(groups)
                positions = [categories.index(x)-.4+width/2+j*width for x in xs]
                bars = ax.bar(positions, ys, width, yerr=errors, capsize=3, label=series, color=color)
                error_artist = bars.errorbar
                for item, bar in zip(items, bars):
                    item['element_id'] = 'data-row-'+str(item['source_index'])
                    bar.set_gid(item['element_id'])
                    if not math.isclose(bar.get_height(), item['y'], rel_tol=1e-12, abs_tol=1e-12):
                        raise ValueError('Bar height differs from input')
                    checks.append({'row_id':item['row_id'], 'artist_value':float(bar.get_height())})
                ax.set_xticks(range(len(categories)), categories, rotation=spec.get('rotation', 0))
            else:
                line, = ax.plot(xs, ys, marker=('o','s','^','D','v','P')[j%6], markerfacecolor='none' if j%2 else color, markeredgewidth=1.35, linewidth=spec.get('line_width',1.8), markersize=spec.get('marker_size',5), linestyle='-' if spec['kind']=='line' else 'None', color=color, label=series)
                line.set_gid('series-'+str(j))
                for k, item in enumerate(items):
                    item['element_id'] = 'series-'+str(j)
                    item['point_index'] = k
                    if float(line.get_ydata()[k]) != item['y'] or float(line.get_xdata()[k]) != item['x']:
                        raise ValueError('Point coordinates differ from input')
                    checks.append({'row_id':item['row_id'], 'artist_value':float(line.get_ydata()[k])})
                if errors is not None:
                    error_artist = ax.errorbar(xs, ys, yerr=errors, fmt='none', ecolor=color, capsize=3)
            if errors is not None:
                stems = error_artist.lines[2][0]
                stems.set_gid(f'errors-{j}')
                coords = positions if spec['kind']=='bar' else xs
                for k,(item,segment) in enumerate(zip(items,stems.get_segments(),strict=True)):
                    bounds = [item['y']-item['error'],item['y']+item['error']]
                    if any(not math.isclose(x,coords[k]) or not math.isclose(y,bound)
                           for (x,y),bound in zip(segment,bounds,strict=True)):
                        raise ValueError('Error-bar coordinates differ from source')
                    item.update(error_id=f'errors-{j}',error_index=k,error_bounds=bounds)
        ax.set(xlabel=spec['xlabel'], ylabel=spec['ylabel'], title=spec.get('title',''), yscale=spec.get('yscale','linear'))
        if 'ylim' in spec:
            ax.set_ylim(spec['ylim'])
        legend = ax.legend(title=spec.get('legend_title'),frameon=False,loc='upper left',bbox_to_anchor=(1,1))
        labels = [t.get_text() for t in legend.get_texts()]
        if labels != list(groups):
            raise ValueError('Missing or reordered legend series')
        for handle,expected in zip(legend.legend_handles,rgba,strict=True):
            actual = handle.get_facecolor() if spec['kind']=='bar' else handle.get_color()
            if to_rgba(actual) != expected:
                raise ValueError('Incorrect legend color')
        if spec.get('error_meaning'):
            fig.supxlabel('Error bars: '+spec['error_meaning'], fontsize=9)
        dpi = spec.get('dpi', 300)
        if not isinstance(dpi, int) or dpi < 72 or dpi > 1200:
            raise ValueError('DPI outside supported range')
        fig.set_dpi(dpi)
        with warnings.catch_warnings():
            warnings.filterwarnings('error', message='constrained_layout not applied.*')
            warnings.filterwarnings('error', message='Glyph .* missing from font.*')
            layout = inspect_layout(fig,ax,legend,spec)
            for fmt in ('svg','png','pdf'):
                fig.savefig(out/('figure.'+fmt), dpi=dpi, transparent=spec.get('transparent',False))
    finally:
        plt.close(fig)
    import xml.etree.ElementTree as ET
    svg = ET.parse(out/'figure.svg')
    ids = {e.get('id') for e in svg.iter()}
    texts = {''.join(e.itertext()) for e in svg.iter('{http://www.w3.org/2000/svg}text')}
    if not {m['element_id'] for m in mapping} <= ids or not set(labels) <= texts:
        raise ValueError('Export lost data IDs or editable legend labels')
    input_name = Path(data_path).name if Path(data_path).suffix.lower()=='.csv' else 'data.json'
    (out/input_name).write_bytes(Path(data_path).read_bytes())
    (out/'spec.json').write_bytes(Path(spec_path).read_bytes())
    (out/'chart.py').write_bytes(Path(__file__).read_bytes())
    record={'layout':layout,'input_file':input_name,'legend':dict(zip(labels,map(to_hex,rgba))),'data_sha256':sha(data_path),'spec_sha256':sha(spec_path),'matplotlib':matplotlib.__version__,
            'font':font, 'dpi':dpi,'color_space':'RGB', 'mapping':mapping,'artist_checks':checks,
            'limits':['No significance or aggregation is inferred','Visual inspection still required','PDF embeds fonts; SVG retains text'],
            'exports':{f:sha(out/('figure.'+f)) for f in ('svg','png','pdf')}}
    (out/'provenance.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    return record

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('data');p.add_argument('spec');p.add_argument('out');a=p.parse_args()
    (restyle if Path(a.data).is_dir() else build)(a.data,a.spec,a.out)
