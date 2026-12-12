"""Draw a labeled matrix or supplied box summaries from UTF-8 CSV."""
import argparse
import csv
import hashlib
import json
import math
import warnings
from pathlib import Path
from xml.etree import ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, to_hex
from matplotlib.patches import Rectangle


def render(source, config, output):
    source,config,output=map(Path,(source,config,output))
    spec=json.loads(config.read_text(encoding="utf-8-sig"))
    with source.open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream,strict=True)
        headers=reader.fieldnames or []
        rows=list(reader)
    kind=spec["kind"]
    if kind not in ("heatmap","box") or not rows or len(headers)!=len(set(headers)):
        raise ValueError("Use heatmap or box and a nonempty table with unique headers")
    fields=spec["columns"] if kind=="heatmap" else ["whislo","q1","med","q3","whishi"]
    if not fields or len(set(fields))!=len(fields) or spec["label"] in fields:
        raise ValueError("Supply distinct numeric columns and a separate label")
    for field in [spec["label"],*fields]:
        if field not in headers:
            raise ValueError(f"Missing column {field!r}. Check headers {headers}")
    labels,values=[],[]
    for i,row in enumerate(rows,1):
        if None in row or None in row.values():
            raise ValueError(f"Record {i}: check column count")
        name=row[spec["label"]]
        if not name.strip() or name in labels:
            raise ValueError(f"Record {i}: blank or duplicate label")
        labels.append(name)
        nums=[]
        for field in fields:
            try:
                number=float(row[field])
                if not math.isfinite(number):
                    raise ValueError
            except ValueError as exc:
                raise ValueError(f"Record {i}, column {field}: check missing values or units") from exc
            nums.append(number)
        if kind=="box" and nums!=sorted(nums):
            raise ValueError(f"Record {i}: check whiskers and quartile order")
        values.append(nums)
    dpi=spec.get("dpi",300)
    if not isinstance(dpi,int) or not 72<=dpi<=1200 or not spec["unit"].strip():
        raise ValueError("Supply DPI 72–1200 and units")
    if kind=="box" and not spec.get("whisker_meaning","").strip():
        raise ValueError("Specify what the whiskers represent")
    mapping=[]
    output.mkdir(exist_ok=True,parents=True)
    with plt.rc_context({"svg.fonttype":"none","pdf.fonttype":42,"font.family":spec.get("font","DejaVu Sans"),
                         "font.size":spec.get("font_size",10),"text.parse_math":False}), warnings.catch_warnings():
        warnings.filterwarnings("error",message="Glyph .* missing.*")
        warnings.filterwarnings("error",message="constrained_layout not applied.*")
        fig,ax=plt.subplots(figsize=spec.get("size_inches",[6,3.6]),dpi=dpi,layout="constrained")
        try:
            ax.set_title(spec["title"],loc="left",weight="bold",pad=12)
            if kind=="heatmap":
                lo,hi=spec["range"]
                if not math.isfinite(lo) or not math.isfinite(hi) or lo>=hi or any(not lo<=v<=hi for r in values for v in r):
                    raise ValueError("Color range must span all observations")
                norm=Normalize(lo,hi)
                cmap=matplotlib.colormaps[spec.get("cmap","viridis")]
                ax.set(xlim=(0,len(fields)),ylim=(len(rows),0))
                ax.set_xticks([i+.5 for i in range(len(fields))],fields,rotation=spec.get("rotation",0))
                ax.set_yticks([i+.5 for i in range(len(rows))],labels)
                ax.tick_params(length=0,pad=6)
                ax.spines[:].set_visible(False)
                for i,nums in enumerate(values):
                    for j,v in enumerate(nums):
                        gid=f"cell-{i}-{j}"
                        color=cmap(norm(v))
                        rect=Rectangle((j,i),1,1,facecolor=color,edgecolor="white",gid=gid)
                        ax.add_patch(rect)
                        lum=sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)
                                for w,x in zip((.2126,.7152,.0722),color))
                        if spec.get("annotate",True):
                            ax.text(j+.5,i+.5,rows[i][fields[j]],ha="center",va="center",
                                    color="black" if lum>.179 else "white")
                        mapping.append(dict(record=i+1,label=labels[i],field=fields[j],value=v,element=gid,fill=to_hex(color)))
                fig.colorbar(matplotlib.cm.ScalarMappable(norm,cmap),ax=ax,label=spec["unit"],pad=.03)
            else:
                if any(k.lower() in ("outliers","fliers") for k in headers):
                    raise ValueError("Use a dedicated renderer to retain supplied outliers")
                stats=[dict(zip(fields,v),label=name,fliers=[]) for v,name in zip(values,labels)]
                artists=ax.bxp(stats,showfliers=False,patch_artist=True,widths=.5,
                               boxprops={"facecolor":"#CCE2F2","edgecolor":"#20568A"},
                               medianprops={"color":"#B14420","linewidth":2})
                for i,nums in enumerate(values):
                    ids=[]
                    for part,items in artists.items():
                        count=2 if part in ("whiskers","caps") else 1
                        for j,item in enumerate(items[i*count:(i+1)*count]):
                            gid=f"box-{i}-{part}-{j}"
                            item.set_gid(gid)
                            ids.append(gid)
                    mapping.append(dict(record=i+1,label=labels[i],values=dict(zip(fields,nums)),elements=ids))
                ax.set_ylabel(spec["unit"])
                ax.spines[["top","right"]].set_visible(False)
                fig.supxlabel("Whiskers: "+spec["whisker_meaning"],fontsize=9)
            fig.canvas.draw()
            renderer=fig.canvas.get_renderer()
            boxes=[]
            for t in [*ax.texts,*ax.get_xticklabels(),*ax.get_yticklabels()]:
                box=t.get_window_extent(renderer)
                if any(box.overlaps(b) for b in boxes):
                    raise ValueError("Label overlap. Increase size or reduce annotation density")
                boxes.append(box)
            fig.set_layout_engine("none")
            for fmt in ("png","svg","pdf"):
                fig.savefig(output/("figure."+fmt),dpi=dpi)
        finally:
            plt.close(fig)
    ids={e.get("id") for e in ET.parse(output/"figure.svg").iter()}
    for row in mapping:
        if not set(row.get("elements",[row.get("element")]))<=ids:
            raise ValueError("Missing exported marks")
    for path,name in [(source,"input.csv"),(config,"spec.json"),(Path(__file__),"summary_chart.py")]:
        (output/name).write_bytes(path.read_bytes())
    report=dict(mapping=mapping,dpi=dpi,kind=kind,sha256={n:hashlib.sha256((output/n).read_bytes()).hexdigest()
        for n in ("input.csv","spec.json","figure.svg","figure.png","figure.pdf")})
    (output/"provenance.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("source","config","output"):
        parser.add_argument(arg)
    render(**vars(parser.parse_args()))
