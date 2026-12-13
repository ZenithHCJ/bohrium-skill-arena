"""Independently check archived evidence, diagram endpoints and on-page labels."""
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path


class Figures(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items=[]
        self.active=False

    def handle_starttag(self, tag, attrs):
        if tag=="figure":
            self.active=True
            self.items.append([])

    def handle_endtag(self,tag):
        if tag=="figure":
            self.active=False

    def handle_data(self,data):
        if self.active:
            self.items[-1].append(data)

    def captions(self):
        return [" ".join(" ".join(items).split()) for items in self.items]


def require(condition,message):
    if not condition:
        raise ValueError(message)


def verify_sources(model, folder):
    folder=Path(folder).resolve()
    sources={}
    for src in model["sources"]:
        name=src["id"]
        path=(folder/src["file"]).resolve()
        require(path.is_relative_to(folder), "Source outside archive")
        raw=path.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==src["sha256"],name+": source hash changed")
        text=raw.decode("utf-8-sig")
        if src["format"]=="html-figures":
            parser=Figures()
            parser.feed(text)
            sources[name]=parser.captions()
        else:
            require(src["format"]=="text-lines","Use UTF-8 text lines or HTML figure captions")
            sources[name]=text.splitlines()
    count=0
    for record in model["nodes"]+model["edges"]+model["zones"]:
        if record.get("role")=="layout" and record in model["zones"]:
            continue
        ref=record["evidence"]
        chunks=sources[ref["source"]]
        n=ref["section"]
        require(type(n) is int and 1<=n<=len(chunks),record["id"]+": missing section")
        require(ref["quote"].strip() and ref["quote"] in chunks[n-1],record["id"]+": quote absent at declared section")
        count+=1
    return count


def verify(folder,reference):
    folder=Path(folder)
    model=json.loads((folder/"model.json").read_text(encoding="utf8"))
    layout=json.loads((folder/"layout.json").read_text(encoding="utf8"))
    require(reference==model,"Edited ledger differs from reviewed version")
    def collect(ext):
        indexed={}
        for el in ET.parse(folder/("figure."+ext)).iter():
            key=el.get("id")
            if key:
                require(key not in indexed,"Duplicate ID "+key)
                indexed[key]=el
        return indexed
    cells,svg=collect("drawio"),collect("svg")
    for layer,prefixes in [("Regions",("zone-",)),("Entities",("node-","inner-")),
                           ("Relations",("edge-",)),("Annotations",("legend-","key-","title"))]:
        require(cells[layer].get("parent")=="0",layer+": missing layer")
        for key,cell in cells.items():
            if key.startswith(prefixes) and not (key.endswith("-stop") and key[:-5] in cells and cells[key[:-5]].get("edge")):
                require(cell.get("parent")==layer,key+": wrong layer")
    require({k for k in cells if k.startswith("node-")}=={"node-"+n["id"] for n in model["nodes"]},"Node coverage")
    require({k for k,c in cells.items() if c.get("edge") and k.startswith("edge-")}=={"edge-"+e["id"] for e in model["edges"]},"Edge coverage")
    for n in model["nodes"]:
        key=n["id"]
        expected=layout[key]["label"]
        require(expected in n["labels"] and cells["node-"+key].get("value")==expected,"Draw.io label "+key)
        require(svg["label-"+key].find(".//{*}text").text==expected,"SVG label "+key)
        box=cells["node-"+key].find("mxGeometry")
        zone=cells["zone-"+n["zone"]].find("mxGeometry")
        for axis,length in [("x","width"),("y","height")]:
            start=float(box.get(axis))-float(zone.get(axis))
            require(0<=start<=float(zone.get(length))-float(box.get(length)),key+": outside zone")
    styles={"binding":("none",[]),"activation":("block",["tip"]),"inhibition":("none",["stop"]),
            "modification":("diamond",["tip"]),"phosphorylation":("diamond",["tip"]),"transport":("open",["wing1","wing2"])}
    for e in model["edges"]:
        key="edge-"+e["id"]
        c=cells[key]
        require((c.get("source"),c.get("target"))==("node-"+e["from"],"node-"+e["to"]),key+": reversed or misdirected")
        tip,parts=styles[e["kind"]]
        require("endArrow="+tip+";" in c.get("style"),key+": wrong endpoint")
        require((key+"-stop" in cells)==(e["kind"]=="inhibition"),key+": wrong stop")
        require({p for p in ("tip","stop","wing1","wing2") if key+"-"+p in svg}==set(parts),key+": SVG endpoint")
        # Matplotlib SVG coordinates are points, while the draw.io canvas is at 96 dpi.
        def center(node):
            g=cells["node-"+node].find("mxGeometry")
            return [float(g.get(axis))+float(g.get(size))/2 for axis,size in (("x","width"),("y","height"))]
        x,y=center(e["from"])
        u,v=center(e["to"])
        dx,dy=(u>x)-(u<x),(v>y)-(v<y)
        if "stop" in parts:
            bar=cells[key+"-stop"]
            g=bar.find("mxGeometry")
            w,h=(2,16) if dx else (16,2)
            require(bar.get("parent")==key and g.get("relative")=="1" and g.get("x")=="1" and g.get("y")=="0"
                    and (int(g.get("width")),int(g.get("height")))==(w,h)
                    and g.find("mxPoint").attrib=={"x":str(-w//2-3*dx),"y":str(-h//2-3*dy),"as":"offset"},
                    key+": detached or misplaced inhibition bar")
        def read_path(name):
            group=svg[name]
            path=group.find("{*}path")
            require(path is not None and not group.get("transform") and not path.get("transform"),name+": transformed or missing path")
            nums=[float(t) for t in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?",path.get("d"))]
            return list(zip(nums[::2],nums[1::2],strict=True))
        def near(point,a,b):
            require(abs(point[0]-.75*a)<.01 and abs(point[1]-.75*b)<.01,key+": SVG direction or endpoint")
        shaft=read_path(key)
        require(len(shaft)==2,key+": shaft")
        near(shaft[0],x+67*dx,y+25*dy)
        tx,ty=u-69*dx,v-27*dy
        gap=8 if "tip" in parts else 0
        near(shaft[1],tx-gap*dx,ty-gap*dy)
        if "tip" in parts:
            poly=read_path(key+"-tip")
            require(len(poly)==(3 if tip=="block" else 4),key+": tip shape")
            near(poly[0],tx,ty)
            near(poly[1],tx-10*dx-6*dy,ty-10*dy+6*dx) if tip=="block" else near(poly[2],tx-14*dx,ty-14*dy)
        if "stop" in parts:
            stop=read_path(key+"-stop")
            near(stop[0],tx-8*dy,ty+8*dx)
            near(stop[1],tx+8*dy,ty-8*dx)
        for wing in ("wing1","wing2"):
            if wing in parts:
                near(read_path(key+"-"+wing)[1],tx,ty)
        proposed=e["certainty"]=="proposed"
        require(("dashed=1;" in c.get("style"))==proposed and ("stroke-dasharray" in ET.tostring(svg[key],encoding="unicode"))==proposed,key+": certainty")
        require(svg["key-"+e["kind"]].find(".//{*}text").text==e["kind"],key+": missing legend")
    return {"nodes":len(model["nodes"]),"edges":len(model["edges"])}


def verify_delivery(folder, reference, original_layout, patch=None):
    """Verify a complete native export against separately retained inputs."""
    import pathway
    import pymupdf
    from PIL import Image,ImageChops
    folder=Path(folder)
    expected=pathway.revise(reference,original_layout,patch) if patch else original_layout
    pathway.validate(reference,expected)
    def load(name):
        return json.loads((folder/name).read_text(encoding="utf8"))
    require(load("layout.json")==expected,"Layout differs from the requested edit")
    audit=load("audit.json")
    require(audit["changes"]==patch and audit["base"]==pathway.digest([reference,expected])
            and audit["original"]==pathway.digest([reference,original_layout]),"Edit history mismatch")
    result=verify(folder,reference)
    svg={e.get("id"):e for e in ET.parse(folder/"figure.svg").iter() if e.get("id")}
    cells={e.get("id"):e for e in ET.parse(folder/"figure.drawio").iter() if e.get("id")}
    def visible(key):
        for el in svg[key].iter():
            style=el.get("style","").replace(" ","").lower()
            require(el.get("display")!="none" and el.get("visibility")!="hidden"
                    and el.get("opacity") not in ("0","0.0") and "display:none" not in style
                    and "visibility:hidden" not in style and not re.search(r"(?:^|;)opacity:0(?:\.0+)?(?:;|$)",style),
                    key+": hidden mark")
    for key in svg:
        if key.startswith(("edge-","label-","legend-","key-","node-","header-")):
            visible(key)
    for z in reference["zones"]:
        require(cells["zone-"+z["id"]].get("value")==z["label"] and
                svg["header-"+z["id"]].find(".//{*}text").text==z["label"],"Wrong zone label")
    expected_legend={e["kind"] for e in reference["edges"]}
    if any(e["certainty"]=="proposed" for e in reference["edges"]):
        expected_legend.add("proposed")
    if {"protein","gene"} <= {n["type"] for n in reference["nodes"]}:
        expected_legend.update(["protein","gene"])
    for name in expected_legend:
        require("legend-"+name in cells and "legend-"+name in svg and cells["key-"+name].get("value")==name
                and svg["key-"+name].find(".//{*}text").text==name,"Missing or mislabeled legend "+name)
    require({k[4:] for k in svg if k.startswith("key-")}==expected_legend,"Legend coverage")
    for edge in reference["edges"]:
        kind=edge["kind"]
        paint=pathway.PAINT[kind][0].lower()
        for key in ("edge-"+edge["id"],"legend-"+kind):
            style=svg[key].find("{*}path").get("style","").lower().replace(" ","")
            require("stroke:"+paint in style and "strokecolor="+paint in cells[key].get("style","").lower(),
                    key+": paint mismatch")
        require(cells["key-"+kind].get("value")==kind,"Draw.io legend mismatch")
    with Image.open(folder/"figure.png") as png:
        png.load()
        dpi=reference.get("dpi",180)
        require(png.format=="PNG" and all(abs(v-dpi)<1 for v in png.info.get("dpi",(0,0))),"PNG density")
        target=Image.new("RGB",png.size,"white")
        alpha=png.convert("RGBA")
        target.paste(alpha,mask=alpha.getchannel("A"))
        require(target.convert("L").getextrema()[0]<170,"Blank PNG")
    with pymupdf.open(folder/"figure.pdf") as pdf:
        require(len(pdf)==1,"PDF page count")
        page=pdf[0]
        words="".join(page.get_text().split())
        require(all("".join(v["label"].split()) in words for v in expected.values()),"PDF label missing")
        fonts=page.get_fonts()
        require(fonts and all(pdf.extract_font(f[0])[3] for f in fonts),"PDF font missing")
        pix=page.get_pixmap(dpi=dpi,alpha=False)
        require(abs(pix.width-target.width)<=1 and abs(pix.height-target.height)<=1,"PDF size mismatch")
        rendered=Image.frombytes("RGB",(pix.width,pix.height),pix.samples).resize(target.size)
        from PIL import ImageStat,ImageFilter
        def mean(im):
            return ImageStat.Stat(im.convert("L")).mean[0]
        diff=ImageChops.difference(target.filter(ImageFilter.GaussianBlur(2)),rendered.filter(ImageFilter.GaussianBlur(2)))
        result["relative_difference"]=round(mean(diff)/max(.01,255-mean(target)),4)
        require(result["relative_difference"]<.25,"PNG and PDF diverge; inspect both")
    for suffix in ("png","pdf","drawio","svg"):
        name="figure."+suffix
        require(hashlib.sha256((folder/name).read_bytes()).hexdigest()==audit["hashes"][name],name+": changed after render")
    return result


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Check native pathway exports against reviewed inputs")
    parser.add_argument("model",type=Path)
    parser.add_argument("archive",help="Source directory or - to skip source check explicitly")
    parser.add_argument("output",type=Path)
    parser.add_argument("layout",type=Path,nargs="?")
    parser.add_argument("patch",type=Path,nargs="?")
    args=parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf8"))
    model=read(args.model)
    count=verify_sources(model,args.archive) if args.archive!="-" else None
    if args.layout:
        results=verify_delivery(args.output,model,read(args.layout),read(args.patch) if args.patch else None)
    else:
        results=verify(args.output,model)
    print(json.dumps(dict(verified_refs=count,delivery_checked=bool(args.layout),**results)))
