"""Wide-table panels with explicit series fields and absolute confidence bounds."""
import argparse
import csv
import hashlib
import json
import math
import re
import warnings
from pathlib import Path
from xml.etree import ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex, to_rgba


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(raw):
    value = float(raw)
    require(math.isfinite(value), "Nonfinite observation")
    return value


def verify_svg(folder):
    """Read exported SVG geometry back against CSV, without trusting mapping values."""
    folder = Path(folder)
    report = json.loads((folder/"provenance.json").read_text(encoding="utf8"))
    for name,key in [("input.csv","source_sha256"),("spec.json","spec_sha256")]:
        require(digest(folder/name)==report[key], f"Changed {name}. Rebuild from the authorized source")
    spec = json.loads((folder/"spec.json").read_text(encoding="utf-8-sig"))
    with (folder/"input.csv").open(encoding="utf-8-sig",newline="") as stream:
        rows=list(csv.DictReader(stream))
    svg=ET.parse(folder/"figure.svg").getroot()
    _,_,width,height=map(float,svg.get("viewBox").split())
    nodes={}
    for node in svg.iter():
        if node.get("id"):
            require(node.get("id") not in nodes,"Duplicate SVG ID")
            nodes[node.get("id")]=node
    checks=0
    def path_xy(node):
        d=node.get("d","").split()
        require(not node.get("transform") and d[::3][:2]==["M","L"],"Unsupported SVG path")
        return [(float(d[i+1]),float(d[i+2])) for i in range(0,len(d)-2,3)]
    for panel,box,limits in zip(spec["panels"],report["axes"],report["limits"],strict=True):
        pid=panel["id"]
        left,bottom,w,h=box
        (xmin,xmax),(ymin,ymax)=limits
        def position(x,y):
            return (width*(left+w*(x-xmin)/(xmax-xmin)),height*(1-bottom-h*(y-ymin)/(ymax-ymin)))
        def near(actual,expected,where):
            require(math.dist(actual,expected)<.001,f"SVG geometry mismatch at {where}")
        indexed=list(enumerate(rows,1))
        if panel.get("order")=="x":
            indexed.sort(key=lambda pair:float(pair[1][panel["x"]]))
        for j,series in enumerate(panel["series"]):
            gid=f"mark-{pid}-{j}"
            bars=panel["kind"]=="bar"
            if not bars:
                group=nodes[gid]
                require(not group.get("transform"),"Transformed series requires review")
                points=group.findall(".//{*}use")
                require(len(points)==len(rows),f"Wrong marker count in {gid}")
            if "low" in series:
                stems=nodes["bounds-"+gid].findall("{*}path")
                require(len(stems)==len(rows),f"Wrong interval count in {gid}")
            for k,(record,row) in enumerate(indexed):
                where=f"{pid}, record {record}, field {series['y']}"
                y=float(row[series["y"]])
                if bars:
                    x=k+(j-(len(panel["series"])-1)/2)*.76/len(panel["series"])
                    bar=nodes[f"{gid}-{k}"]
                    require(not bar.get("transform"),"Transformed bar requires review")
                    mark=bar.find("{*}path")
                    corners=path_xy(mark)
                    require(len(corners)==4,where)
                    half=.38/len(panel["series"])
                    for actual,(dx,value) in zip(corners,[(-half,0),(half,0),(half,y),(-half,y)]):
                        near(actual,position(x+dx,value),where)
                else:
                    x=float(row[panel["x"]])
                    mark=points[k]
                    require(not mark.get("transform"),"Transformed marker requires review")
                    near((float(mark.get("x")),float(mark.get("y"))),position(x,y),where)
                color=to_hex(spec["palette"][series["name"]])
                style=dict(v.strip().split(":",1) for v in mark.get("style","").split(";") if ":" in v)
                fill=style.get("fill","#000000").strip().lower()
                require(fill==color,f"Series paint mismatch at {where}")
                if "low" in series:
                    for actual,key in zip(path_xy(stems[k]),("low","high"),strict=True):
                        near(actual,position(x,float(row[series[key]])),where)
                checks+=1
    return checks


def render(source, spec_file, dest):
    source, spec_file, dest = map(Path, (source, spec_file, dest))
    spec = json.loads(spec_file.read_text(encoding="utf-8-sig"))
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        rows = list(reader)
    require(rows and all(headers) and len(headers)==len(set(headers)), "Check CSV headers and rows")
    require(all(None not in r and None not in r.values() for r in rows), "Ragged CSV")
    panels = spec["panels"]
    for p in panels:
        fields=[p["x"]]+[s[k] for s in p["series"] for k in ("y","low","high") if k in s]
        for field in fields:
            require(field in headers, f"Panel {p['id']} missing column {field!r}. Check mapping against {headers}")
            for i,row in enumerate(rows,1):
                raw=row[field]
                location=f"Panel {p['id']}, record {i}, column {field!r}"
                require(raw.strip(),location+": empty value. Check the source or declare missingness")
                if field!=p["x"] or p["kind"]!="bar" or p.get("order")=="x":
                    try:
                        number(raw)
                    except ValueError as error:
                        raise ValueError(location+": expected a finite number. Check units and decimal format") from error
    keys = [p["id"] for p in panels]
    require(keys and len(keys)==len(set(keys)) and all(re.fullmatch("[A-Za-z][A-Za-z0-9_-]*",k) for k in keys), "Invalid panel IDs")
    cols = spec.get("columns", min(2,len(keys)))
    require(type(cols) is int and 1<=cols<=len(keys), "Invalid column count")
    nr = math.ceil(len(keys)/cols)
    dpi = spec.get("dpi", 200)
    require(type(dpi) is int and 72<=dpi<=1200, "Invalid DPI")
    palette = spec["palette"]
    colors = [to_hex(c) for c in palette.values()]
    require(len(colors)==len(set(colors)) and "#ffffff" not in colors and
            all(to_rgba(c)[3]==1 for c in palette.values()), "Use distinct visible colors")
    mapping, labels = [], []
    dest.mkdir(exist_ok=True,parents=True)
    with plt.rc_context({"svg.fonttype":"none","pdf.fonttype":42,"svg.hashsalt":"panel",
                         "font.family":spec.get("font","DejaVu Sans"),"font.size":10,
                         "axes.spines.top":False,"axes.spines.right":False,
                         "text.parse_math":False}), warnings.catch_warnings():
        warnings.filterwarnings("error",message="Glyph .* missing.*")
        warnings.filterwarnings("error",message="constrained_layout not applied.*")
        fig,axes = plt.subplots(nr,cols,squeeze=False,layout="constrained",dpi=dpi,
                               figsize=spec.get("size_inches",[4.4*cols,3.45*nr]))
        try:
            for ax in axes.flat[len(keys):]:
                ax.remove()
            for ax,p in zip(axes.flat,panels):
                pid, kind = p["id"],p["kind"]
                require(kind in ("line","scatter","bar"),"Unknown panel kind")
                require(all(p[k].strip() for k in ("title","xlabel","ylabel")), "Missing label")
                ax.set_gid("panel-"+pid)
                ax.set(xlabel=p["xlabel"],ylabel=p["ylabel"])
                ax.set_axisbelow(True)
                ax.grid(axis="y",color="#E1E7EC",lw=.7)
                fields = p["series"]
                names = [s["name"] for s in fields]
                require(names and len(set(names))==len(names) and all(n.strip() and not n.startswith("_") and n in palette for n in names),"Missing or duplicate series")
                indexed = list(enumerate(rows,1))
                require(p.get("order","source") in ("source","x"), "Unknown ordering")
                if p.get("order")=="x":
                    indexed.sort(key=lambda pair:number(pair[1][p["x"]]))
                xs = [r[p["x"]] if kind=="bar" else number(r[p["x"]]) for _,r in indexed]
                if kind=="bar":
                    require(len(set(xs))==len(xs) and all(v.strip() for v in xs),"Duplicate or blank category")
                    ax.set_xticks(range(len(xs)),xs,rotation=p.get("rotation",0))
                has_bounds = any("low" in s or "high" in s for s in fields)
                meaning = p.get("interval","").strip()
                require(has_bounds==bool(meaning),"Declare interval meaning")
                for j,s in enumerate(fields):
                    name = s["name"]
                    color = palette[name]
                    gid = f"mark-{pid}-{j}"
                    ys = [number(r[s["y"]]) for _,r in indexed]
                    err = None
                    bounds = [None]*len(xs)
                    if has_bounds:
                        require("low" in s and "high" in s,"All series need paired endpoints")
                        bounds = [[number(r[s["low"]]),number(r[s["high"]])] for _,r in indexed]
                        require(all(a<=y<=b for (a,b),y in zip(bounds,ys)),"Interval excludes center")
                        err = [[abs(y-ab[i]) for y,ab in zip(ys,bounds)] for i in (0,1)]
                    width = .76/len(fields)
                    coords = [i+(j-(len(fields)-1)/2)*width for i in range(len(xs))] if kind=="bar" else xs
                    if kind=="bar":
                        bars = ax.bar(coords,ys,width,label=name,color=color)
                        for k,b in enumerate(bars):
                            b.set_gid(f"{gid}-{k}")
                            require(math.isclose(b.get_height(),ys[k]),"Bar mismatch")
                    else:
                        artist, = ax.plot(xs,ys,color=color,label=name,marker=("o","s","^","D")[list(palette).index(name)%4],
                                          linestyle="-" if kind=="line" else "none",lw=1.8,ms=5)
                        artist.set_gid(gid)
                        require(list(artist.get_xdata())==xs and list(artist.get_ydata())==ys,"Point mismatch")
                    if err:
                        stems = ax.errorbar(coords,ys,yerr=err,fmt="none",ecolor=color,capsize=3).lines[2][0]
                        stems.set_gid("bounds-"+gid)
                        for k,seg in enumerate(stems.get_segments()):
                            require(all(math.isclose(x,coords[k]) and math.isclose(y,v,abs_tol=1e-12)
                                        for (x,y),v in zip(seg,bounds[k],strict=True)),"Interval mismatch")
                    for k,(row,_) in enumerate(indexed):
                        mapping.append(dict(panel=pid,series=name,record=row,x=xs[k],y=ys[k],bounds=bounds[k],
                                            columns=dict(x=p["x"],**{key:s[key] for key in ("y","low","high") if key in s}),
                                            element=f"{gid}-{k}" if kind=="bar" else gid,index=k))
                legend=ax.legend(loc="lower center",bbox_to_anchor=(.5,1),ncol=len(names),frameon=False,
                                 title=meaning or None,fontsize=8,title_fontsize=8)
                title = ax.set_title(pid+"   "+p["title"],loc="left",weight="bold",pad=43 if any(t.get("interval") for t in panels) else 27)
                require([t.get_text() for t in legend.get_texts()]==names,"Legend mismatch")
                labels.extend([title,ax.xaxis.label,ax.yaxis.label,legend.get_title(),*legend.get_texts()])
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            for ax in fig.axes:
                for axis in (ax.xaxis,ax.yaxis):
                    lo,hi=sorted(axis.get_view_interval())
                    labels.extend(t.label1 for t in axis.get_major_ticks() if lo<=t.get_loc()<=hi)
                    labels.append(axis.offsetText)
            boxes=[]
            for text in labels:
                if not text.get_text() or not text.get_visible():
                    continue
                box=text.get_window_extent(renderer)
                require(all(fig.bbox.padded(1).contains(*corner) for corner in box.get_points()),"Clipped text")
                require(not any(box.overlaps(b) for b in boxes),"Text collision: "+text.get_text())
                boxes.append(box)
            limits=[[list(ax.get_xlim()),list(ax.get_ylim())] for ax in fig.axes]
            positions=[list(ax.get_position().bounds) for ax in fig.axes]
            fig.set_layout_engine("none")
            for fmt in ("svg","png","pdf"):
                fig.savefig(dest/("figure."+fmt),dpi=dpi)
        finally:
            plt.close(fig)
    ids={e.get("id") for e in ET.parse(dest/"figure.svg").iter()}
    require(all(m["element"] in ids for m in mapping),"Missing SVG marks")
    for f,name in [(source,"input.csv"),(spec_file,"spec.json"),(Path(__file__),"panels.py")]:
        (dest/name).write_bytes(f.read_bytes())
    report=dict(source_sha256=digest(source),spec_sha256=digest(spec_file),mapping=mapping,
                axes=positions,limits=limits,dpi=dpi,colors=palette,exports={k:digest(dest/("figure."+k)) for k in ("svg","png","pdf")})
    (dest/"provenance.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    report["svg_checks"]=verify_svg(dest)
    (dest/"provenance.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("source","spec","dest"):
        parser.add_argument(arg)
    args=parser.parse_args()
    render(args.source,args.spec,args.dest)
