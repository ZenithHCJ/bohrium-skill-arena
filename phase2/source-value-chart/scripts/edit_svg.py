"""Change one explicit inline SVG paint or stroke width without reserializing other bytes."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from xml.parsers import expat


def edit(source, target, prop, old, new, output):
    source, output=Path(source),Path(output)
    if output.exists() or output.resolve()==source.resolve():
        raise ValueError("Choose a new SVG filename")
    if prop not in ("fill","stroke","stroke-width") or old==new:
        raise ValueError("Expected one paint or width change")
    if prop=="stroke-width":
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",new) or float(new)<=0:
            raise ValueError("Width must be positive")
    elif not re.fullmatch("#[0-9a-fA-F]{6}",new):
        raise ValueError("Use a six-digit hex color")
    raw=source.read_bytes()
    raw.decode("utf8")
    parser=expat.ParserCreate()
    matches=[]
    stack=[]
    group,sep,child=target.partition("/")
    if sep and child not in ("path","rect","line","circle"):
        raise ValueError("Use ID or ID/path for one child")
    def visit(tag,attrs):
        if (not sep and attrs.get("id")==group) or (sep and stack and stack[-1]==group and tag.split(":")[-1]==child):
            matches.append((parser.CurrentByteIndex,attrs))
        stack.append(attrs.get("id"))
    parser.EndElementHandler=lambda tag: stack.pop()
    parser.StartElementHandler=visit
    parser.Parse(raw,True)
    if len(matches)!=1:
        raise ValueError("Target ID absent or ambiguous")
    start,attrs=matches[0]
    tag=re.match(rb"""<(?:[^"'>]|"[^"]*"|'[^']*')*>""",raw[start:]).group()
    key=prop.encode()
    attr=re.compile(rb"""\s([^=\s]+)\s*=\s*(["'])(.*?)\2""",re.S)
    found=[]
    for m in attr.finditer(tag):
        if m[1]==key:
            found.append(m.span(3))
        if m[1]==b"style":
            for part in re.finditer(rb"(?:^|;)\s*"+key+rb"\s*:\s*([^;\s]+)\s*(?=;|$)",m[3]):
                found.append(tuple(m.start(3)+i for i in part.span(1)))
    if len(found)!=1:
        raise ValueError("Expected one explicit attribute or inline style")
    lo,hi=[start+n for n in found[0]]
    if raw[lo:hi]!=old.encode():
        raise ValueError("Old property does not match")
    revised=raw[:lo]+new.encode()+raw[hi:]
    expat.ParserCreate().Parse(revised,True)
    receipt=output.with_suffix(".changes.json")
    if receipt.exists():
        raise ValueError("Choose a new change record")
    with output.open("xb") as stream:
        stream.write(revised)
    report=dict(id=target,property=prop,before=old,after=new,byte_offset=lo,
                source_sha256=hashlib.sha256(raw).hexdigest(),updated_sha256=hashlib.sha256(revised).hexdigest())
    receipt.write_text(json.dumps(report,indent=2),encoding="utf8")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("source","target","property","old","new","output"):
        p.add_argument(key)
    a=p.parse_args()
    edit(a.source,a.target,a.property,a.old,a.new,a.output)
