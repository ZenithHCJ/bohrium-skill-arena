"""Compare PNG against independent PDF and SVG rasterizations on white."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pymupdf
from PIL import Image, ImageFilter


def white(im):
    rgba=im.convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA",im.size,"white"),rgba).convert("RGB")


def compare(a,b):
    if max(abs(x-y) for x,y in zip(a.size,b.size))>1:
        raise ValueError("Export pixel size mismatch")
    b=b.resize(a.size)
    blur=max(1,a.width/700)
    arr=[np.asarray(im.filter(ImageFilter.GaussianBlur(blur)),dtype=float) for im in (a,b)]
    diff=np.abs(arr[0]-arr[1])
    ink=np.maximum(255-arr[0],255-arr[1])
    if ink.sum()<1:
        raise ValueError("No visible content")
    score=float(diff.sum()/ink.sum())
    # Evaluate local differences too: a large filled panel can hide a missing trace.
    local=[]
    for row,mask in zip(np.array_split(diff,4),np.array_split(ink,4)):
        for region,area in zip(np.array_split(row,6,axis=1),np.array_split(mask,6,axis=1)):
            if area.sum()>max(25000,area.size*1.5):
                local.append(float(region.sum()/area.sum()))
    return dict(relative_difference=score,worst_tile=max(local,default=score))


def verify(folder,svg_png):
    folder=Path(folder)
    provenance=json.loads((folder/"provenance.json").read_text(encoding="utf8"))
    dpi=provenance["dpi"]
    with Image.open(folder/"figure.png") as png:
        target=white(png)
        if any(abs(v-dpi)>1 for v in png.info.get("dpi",(0,0))):
            raise ValueError("PNG density mismatch")
    with pymupdf.open(folder/"figure.pdf") as doc:
        if len(doc)!=1:
            raise ValueError("Expected one page")
        page=doc[0]
        raster=page.get_pixmap(dpi=dpi,alpha=False)
        pdf=Image.frombytes("RGB",(raster.width,raster.height),raster.samples)
        fonts=page.get_fonts()
        if not fonts or not all(doc.extract_font(f[0])[3] for f in fonts):
            raise ValueError("Missing PDF font embedding")
        text="".join(page.get_text().split())
    svg=ET.parse(folder/"figure.svg")
    labels=["".join("".join(t.itertext()).split()) for t in svg.iter("{http://www.w3.org/2000/svg}text")]
    if not labels or any(label not in text for label in labels):
        raise ValueError("SVG and PDF text differ; review math and font encodings")
    with Image.open(svg_png) as raster:
        metrics={"svg":compare(target,white(raster)),"pdf":compare(target,pdf)}
    metrics["review_required"]=any(m["relative_difference"]>.20 or m["worst_tile"]>.55 for m in metrics.values())
    metrics["svg_labels"]=len(labels)
    return metrics


if __name__=="__main__":
    import sys
    print(json.dumps(verify(*sys.argv[1:]),indent=2))
