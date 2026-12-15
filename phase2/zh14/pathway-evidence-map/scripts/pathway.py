"""Render a reviewed, source-bound pathway ledger. Python 3.10+, matplotlib 3.7+."""
import argparse
import copy
import hashlib
import json
import math
import re
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path

PAINT = {"phosphorylation": ("#744896","diamond"), "activation": ("#126B68", "block"), "inhibition": ("#AB3D32", "T"),
         "binding": ("#535E70", "none"), "transport": ("#365AAA", "open"),
         "modification": ("#744896", "diamond")}
INK = "#183047"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


def index(records):
    result = {}
    for item in records:
        key = item["id"]
        require(re.fullmatch("[A-Za-z][A-Za-z0-9_-]*", key) and key not in result,
                f"Invalid or duplicate ID {key}")
        result[key] = item
    return result


def validate(model, layout):
    sources = index(model["sources"])
    zones = index(model["zones"])
    facts = index(model["nodes"] + model["edges"] + model["zones"])
    nodes = index(model["nodes"])
    require(zones and nodes and model["edges"], "Need zones, nodes and edges")
    require(set(layout)==set(nodes), "Layout has missing or extra entities")
    occupied = {}
    for key, fact in facts.items():
        if key in zones and fact.get("role")=="layout":
            require(not fact.get("membrane") and fact["label"] in ("Input","Target","Partner","Regulator","Output","Context","Mediator","Effector","Upstream","Downstream"), "Layout lanes must not imply localization")
            continue
        ref = fact["evidence"]
        require(ref["source"] in sources and ref["locator"].strip() and ref["quote"].strip()
                and ref["quote"] in sources[ref["source"]]["text"], f"{key}: verify source, locator and quotation")
        require(fact.get("reviewed") is True, f"{key}: review primary evidence first")
    for key, node in nodes.items():
        view = layout[key]
        require(set(view)=={"label","row"},f"{key}: unknown presentation fields")
        require(node["zone"] in zones, f"{key}: unknown compartment")
        require(view["label"].strip() and view["label"] in node["labels"], f"{key}: unapproved alias")
        require(node["type"] in ("gene","protein","complex","receptor","process","other"), f"{key}: type")
        if node["type"]=="receptor" and node.get("transmembrane"):
            require(zones[node["zone"]].get("membrane") is True, f"{key}: membrane location required")
        row = view["row"]
        require(type(row) is int and 0<=row<20, f"{key}: invalid row")
        pos = (list(zones).index(node["zone"]),row)
        require(pos not in occupied, f"{key}: cell already occupied")
        occupied[pos]=key
    coords={name:pos for pos,name in occupied.items()}
    routes=set()
    for edge in model["edges"]:
        key,a,b,kind=edge["id"],edge["from"],edge["to"],edge["kind"]
        require(a in nodes and b in nodes and a!=b, f"{key}: invalid endpoints")
        require(kind in PAINT and edge["certainty"] in ("supported","proposed"), f"{key}: unknown relation or certainty")
        if kind=="transport":
            require(all(zones[nodes[k]["zone"]].get("role")!="layout" for k in (a,b)),f"{key}: transport needs actual compartments")
            require(nodes[a]["zone"]!=nodes[b]["zone"] and nodes[a].get("identity")
                    and nodes[a]["identity"]==nodes[b].get("identity"), f"{key}: verify transported identity and locations")
        x,y=coords[a]
        u,v=coords[b]
        require(x==u or y==v, f"{key}: align endpoints on one row or column")
        dx,dy=(u>x)-(u<x),(v>y)-(v<y)
        while (x,y)!=(u,v):
            step=(x+dx,y+dy)
            segment=tuple(sorted(((x,y),step)))
            require(segment not in routes, f"{key}: overlapping connector")
            routes.add(segment)
            if step!=(u,v):
                require(step not in occupied, f"{key}: connector crosses node or edge")
                occupied[step]=key
            x,y=step
    return coords


def arrange(model, budget=4000):
    """Assign rows only. Never change a zone, endpoint, claim or alias list."""
    nodes=index(model["nodes"])
    zones=index(model["zones"])
    parent={k:k for k in nodes}
    def find(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    for edge in model["edges"]:
        a,b=edge["from"],edge["to"]
        require(a in nodes and b in nodes,"Missing endpoint: "+edge["id"])
        if nodes[a]["zone"]!=nodes[b]["zone"]:
            parent[find(b)]=find(a)
    groups={}
    for k,node in nodes.items():
        require(node["zone"] in zones and node.get("labels"),k+": check zone or labels")
        groups.setdefault(find(k),[]).append(k)
    for group in groups.values():
        require(len({nodes[k]["zone"] for k in group})==len(group),
                "Cannot align these endpoints without a bend: "+", ".join(group))
    blocks=list(groups.values())
    require(len(blocks)<=20,"Split dense graph into reviewed panels")
    # A compact permutation often suffices. Try denser arrangements first.
    layout={}
    attempts=0
    def search(i,limit):
        nonlocal attempts
        if attempts>=budget:
            raise ValueError("Layout search budget reached; supply explicit rows or use a custom route")
        if i==len(blocks):
            try:
                validate(model,layout)
            except ValueError as err:
                if not any(s in str(err) for s in ("crosses node","overlapping connector")):
                    raise
                return None
            return copy.deepcopy(layout)
        for row in range(limit):
            attempts+=1
            if attempts>budget:
                raise ValueError("Layout search budget reached; provide explicit rows")
            taken={nodes[k]["zone"] for k,v in layout.items() if v["row"]==row}
            if any(nodes[k]["zone"] in taken for k in blocks[i]):
                continue
            for k in blocks[i]:
                layout[k]={"row":row,"label":nodes[k]["labels"][0]}
            result=search(i+1,limit)
            if result is not None:
                return result
            for k in blocks[i]:
                del layout[k]
        return None
    minimum=max(sum(n["zone"]==zone for n in nodes.values()) for zone in zones)
    for limit in range(minimum,len(blocks)+1):
        solution=search(0,limit)
        if solution is not None:
            return solution
    raise ValueError("No straight grid layout found; use a custom route without changing the claims")


def revise(model, original, request):
    require(request["base"]==digest([model,original]),"Stale revision")
    revised=copy.deepcopy(original)
    seen=set()
    require(request["changes"],"Empty revision")
    for op in request["changes"]:
        key,field=op["id"],op["field"]
        require(key in original and field in ("row","label") and (key,field) not in seen,"Unsupported or repeated edit")
        require(original[key][field]==op["before"] and op["before"]!=op["after"],"Unexpected original value")
        seen.add((key,field))
        revised[key][field]=op["after"]
    validate(model,revised)
    return revised


def render(model, layout, out, patch=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Ellipse, FancyBboxPatch, Polygon
    from matplotlib import font_manager
    coords=validate(model,layout)
    original=layout
    if patch:
        layout=revise(model,layout,patch)
        coords=validate(model,layout)
    out=Path(out)
    require(not out.exists() or not any(out.iterdir()),"Choose a fresh output directory")
    nodes=index(model["nodes"])
    zones=list(model["zones"])
    kinds=list(dict.fromkeys(e["kind"] for e in model["edges"]))
    require(not {"phosphorylation","modification"}<=set(kinds),"Use specific legend labels; do not mix indistinguishable diamonds")
    proposed=any(e["certainty"]=="proposed" for e in model["edges"])
    rows=max(y for x,y in coords.values())+1
    width=max(660,len(zones)*210)
    col=width/len(zones)
    footer=110+rows*106
    shapes=[t for t in ("protein","gene") if any(n["type"]==t for n in nodes.values())]
    legend=kinds+(["proposed"] if proposed else [])+(shapes if len(shapes)==2 else [])
    height=footer+34*math.ceil(len(legend)/3)+16
    font=model.get("font","DejaVu Sans")
    font_manager.findfont(font_manager.FontProperties(family=font),fallback_to_default=False)
    dpi=model.get("dpi",180)
    require(type(dpi) is int and 72<=dpi<=600 and width*height*(dpi/96)**2<45000000,"Check output dimensions and DPI")
    root=ET.Element("mxfile",host="app.diagrams.net")
    page=ET.SubElement(root,"diagram",name="Pathway",id="map")
    graph=ET.SubElement(page,"mxGraphModel",pageWidth=str(width),pageHeight=str(height),page="1")
    cells=ET.SubElement(graph,"root")
    ET.SubElement(cells,"mxCell",id="0")
    for layer in ("Regions","Relations","Entities","Annotations"):
        ET.SubElement(cells,"mxCell",id=layer,value=layer,parent="0")
    def layer_for(key):
        if key.startswith("zone-"):
            return "Regions"
        if key.startswith("edge-"):
            return "Relations"
        if key.startswith(("node-","inner-")):
            return "Entities"
        return "Annotations"
    def cell(key,label,x,y,w,h,style):
        c=ET.SubElement(cells,"mxCell",id=key,value=label,parent=layer_for(key),vertex="1",
                        style=style+";html=0;fontSize=14;fontFamily="+font+";fontColor="+INK+";")
        ET.SubElement(c,"mxGeometry",x=str(x),y=str(y),width=str(w),height=str(h),**{"as":"geometry"})
    with plt.rc_context({"svg.fonttype":"none","pdf.fonttype":42,"font.family":font,
                         "svg.hashsalt":"pathway","text.parse_math":False}),warnings.catch_warnings():
        warnings.filterwarnings("error",message="Glyph .* missing.*")
        fig=plt.figure(figsize=(width/96,height/96),dpi=dpi)
        ax=fig.add_axes([0,0,1,1],xlim=(0,width),ylim=(height,0))
        ax.axis("off")
        labels=[]
        def text(key,x,y,label,size,space,bold=False,left=False):
            t=ax.text(x,y,label,fontsize=size,color=INK,va="center",ha="left" if left else "center",
                      weight="bold" if bold else "normal",gid=key,zorder=6)
            labels.append((t,space))
        text("title",16,23,model["title"],14,width-32,True,True)
        cell("title",model["title"],16,4,width-32,36,"text;align=left;fontStyle=1")
        for i,z in enumerate(zones):
            x=i*col+6
            key="zone-"+z["id"]
            fill="#F9F1E2" if z.get("membrane") else ("#ECF4F7" if i%2==0 else "#F3F2FA")
            if z.get("role")=="layout":
                fill="#F4F7FA"
            ax.add_patch(Rectangle((x,50),col-12,footer-60,fc=fill,ec="none",gid=key))
            text("header-"+z["id"],x+col/2-6,72,z["label"],10,col-24,True)
            cell(key,z["label"],x,50,col-12,footer-60,"rounded=0;verticalAlign=top;spacingTop=12;strokeColor=none;fillColor="+fill+";connectable=0")
        points={k:((i+.5)*col,128+j*106) for k,(i,j) in coords.items()}
        for k,(x,y) in points.items():
            node=nodes[k]
            oval=node["type"]=="protein"
            fill="#FFFFFF"
            key="node-"+k
            shape=Ellipse((x,y),132,48) if oval else FancyBboxPatch((x-66,y-24),132,48,
                    boxstyle="round,pad=0,rounding_size=9" if node["type"]!="gene" else "square,pad=0")
            shape.set(fc=fill,ec=INK,lw=1.25,gid=key,zorder=4)
            ax.add_patch(shape)
            text("label-"+k,x,y,layout[k]["label"],11,112,True)
            cell(key,layout[k]["label"],x-66,y-24,132,48,("ellipse" if oval else "rounded="+str(int(node["type"]!="gene")))+";fontStyle=1;fillColor=#FFFFFF;strokeColor="+INK)
            if node["type"]=="complex":
                ax.add_patch(Rectangle((x-61,y-19),122,38,fill=False,ec=INK,lw=.6,zorder=5,gid="inner-"+k))
                cell("inner-"+k,"",x-61,y-19,122,38,"fillColor=none;strokeColor="+INK+";connectable=0")
        def connector(key,start,end,kind,dashed,src=None,dst=None):
            color,tip=PAINT[kind]
            x,y=start
            u,v=end
            dx,dy=(u>x)-(u<x),(v>y)-(v<y)
            def local(a,b):
                return (u-a*dx-b*dy,v-a*dy+b*dx)
            def line(a,b,suffix,dash=False):
                ax.plot([a[0],b[0]],[a[1],b[1]],color=color,lw=1.6,
                        linestyle=(0,(4,3)) if dash else "-",gid=key+suffix,zorder=3)
            line(start,local(8,0) if tip in ("block","diamond") else end,"",dashed)
            if tip=="T":
                line(local(0,8),local(0,-8),"-stop")
            elif tip=="open":
                line(local(10,6),end,"-wing1")
                line(local(10,-6),end,"-wing2")
            elif tip in ("block","diamond"):
                verts=[end,local(10,6),local(10,-6)] if tip=="block" else [end,local(7,5),local(14,0),local(7,-5)]
                ax.add_patch(Polygon(verts,fc=color,ec=color,zorder=3,gid=key+"-tip"))
            stop=tip=="T"
            if stop:
                tip="none"
            c=ET.SubElement(cells,"mxCell",id=key,parent=layer_for(key),edge="1",style=f"endArrow={tip};strokeWidth=2;strokeColor={color};dashed={int(dashed)};")
            geo=ET.SubElement(c,"mxGeometry",relative="1",**{"as":"geometry"})
            if src:
                c.set("source","node-"+src)
                c.set("target","node-"+dst)
            else:
                for name,(px,py) in [("source",start),("target",end)]:
                    anchor=key+"-"+name
                    cell(anchor,"",px-1,py-1,2,2,"opacity=0;strokeColor=none;fillColor=none")
                    c.set(name,anchor)
            if stop:
                # Relative x=1 anchors the bar at the target end of the edge.
                w,h=(2,16) if dx else (16,2)
                bar=ET.SubElement(cells,"mxCell",id=key+"-stop",parent=key,vertex="1",connectable="0",
                                  style="fillColor="+color+";strokeColor=none;movable=0;resizable=0;")
                g=ET.SubElement(bar,"mxGeometry",x="1",y="0",relative="1",width=str(w),height=str(h),**{"as":"geometry"})
                ET.SubElement(g,"mxPoint",x=str(-w//2-3*dx),y=str(-h//2-3*dy),**{"as":"offset"})
        for e in model["edges"]:
            a,b=e["from"],e["to"]
            x,y=points[a]
            u,v=points[b]
            dx,dy=(u>x)-(u<x),(v>y)-(v<y)
            connector("edge-"+e["id"],(x+dx*67,y+dy*25),(u-dx*69,v-dy*27),
                      e["kind"],e["certainty"]=="proposed",a,b)
        for i,kind in enumerate(legend):
            x=18+i%3*(width/3)
            y=footer+14+i//3*34
            if kind in shapes:
                sample=Ellipse((x+20,y),38,18) if kind=="protein" else Rectangle((x+1,y-9),38,18)
                sample.set(fc="#FFFFFF",ec=INK,lw=1.25,gid="legend-"+kind)
                ax.add_patch(sample)
                cell("legend-"+kind,"",x+1,y-9,38,18,("ellipse" if kind=="protein" else "rounded=0")+";strokeColor="+INK+";fillColor=#FFFFFF")
            elif kind=="proposed":
                ax.plot([x,x+40],[y,y],ls="--",color=INK,gid="legend-proposed")
                cell("legend-proposed","",x,y,40,1,"shape=line;dashed=1;strokeColor="+INK)
            else:
                connector("legend-"+kind,(x,y),(x+40,y),kind,False)
            text("key-"+kind,x+51,y,kind,10,width/3-70,left=True)
            cell("key-"+kind,kind,x+51,y-12,width/3-70,24,"text;align=left")
        try:
            fig.canvas.draw()
            for label,available in labels:
                box=label.get_window_extent(fig.canvas.get_renderer())
                require(box.width<=available*dpi/96 and box.height<32*dpi/96,
                        "Label does not fit: "+label.get_text())
            out.mkdir(parents=True,exist_ok=True)
            for fmt in ("svg","pdf","png"):
                fig.savefig(out/("figure."+fmt),dpi=dpi)
        finally:
            plt.close(fig)
    ET.ElementTree(root).write(out/"figure.drawio",encoding="utf-8",xml_declaration=True)
    svg=ET.parse(out/"figure.svg")
    ids={el.get("id") for el in svg.iter()}
    require(all(el.get_gid() in ids for el,_ in labels),"Missing SVG label")
    for e in model["edges"]:
        key="edge-"+e["id"]
        suffix={"activation":"-tip","inhibition":"-stop","binding":"","transport":"-wing1","modification":"-tip","phosphorylation":"-tip"}[e["kind"]]
        require(key in ids and key+suffix in ids,"Missing SVG edge or terminator")
    require(len(ids-{None})==sum(1 for el in svg.iter() if el.get("id")),"Duplicate SVG IDs")
    audit=dict(layout_only=[z["id"] for z in zones if z.get("role")=="layout"],base=digest([model,layout]),original=digest([model,original]),changes=patch,
               case_id=model["case_id"],dpi=dpi,uncertain=[e["id"] for e in model["edges"] if e["certainty"]=="proposed"],
               evidence={i["id"]:i["evidence"] for field in ("zones","nodes","edges") for i in model[field] if "evidence" in i},
               hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob("figure.*")})
    for name,data in [("model",model),("layout",layout),("audit",audit)]:
        (out/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    (out/"pathway.py").write_bytes(Path(__file__).read_bytes())
    return audit


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("layout")
    p.add_argument("output")
    p.add_argument("--patch")
    args=p.parse_args()
    def read(path):
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    model=read(args.model)
    layout=arrange(model) if args.layout=="auto" else read(args.layout)
    render(model,layout,args.output,read(args.patch) if args.patch else None)
