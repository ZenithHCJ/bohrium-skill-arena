"""Apply an approved edit list to vector originals or measure changed pixels."""
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from local_edit import patch


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def structure(raw):
    return [(e.tag, e.get("id"), e.get("parent"), e.get("source"), e.get("target"))
            for e in ET.fromstring(raw).iter()]


def apply(plan, dest):
    """Validate against original bytes. Publish only complete sets of related edits."""
    from local_edit import spans
    from uuid import uuid4
    from xml.parsers import expat
    plan, dest = Path(plan), Path(dest)
    req = json.loads(plan.read_text(encoding="utf-8-sig"))
    entries = req["files"]
    strict = req.get("strict", False)
    need(isinstance(strict, bool) and entries and req["request"].strip(), "Check request/strict")
    need(not dest.exists(), "Choose a fresh output directory")
    record = dict(request=req["request"], changes=[], preview="pending", pending=[], repairs=[])
    sources = {}
    for item in entries:
        src = plan.parent / item["source"]
        ext = src.suffix.lower()
        need(ext in {".svg",".drawio"} and ext not in sources, "Provide one original per format")
        buf = src.read_bytes()
        need(hashlib.sha256(buf).hexdigest() == item["sha256"], "Original changed since review")
        need(isinstance(item["edits"], list) and item["edits"], "Empty edit list")
        where = spans(buf)
        sources[ext] = (item, src, buf, where, structure(buf))
    # Without group IDs a multi-format request is a single transaction. An explicit
    # group list (one ID per fragment) permits independent changes across formats.
    multi = len(entries)>1
    explicit = any("groups" in x for x in entries)
    groups, failures = {}, {}
    def hold(key, why):
        if strict:raise ValueError(why)
        failures.setdefault(key,[]).append(why)
    for ext,(item,src,buf,index,tree) in sources.items():
        ids = item.get("groups") if explicit else [
            "formats" if multi else str(i+1) for i in range(len(item["edits"]))]
        need(isinstance(ids,list) and len(ids)==len(item["edits"]) and
             all(isinstance(x,str) and x.strip() for x in ids), "One group ID per edit required")
        for number,(key,edit) in enumerate(zip(ids,item["edits"]),1):
            group = groups.setdefault(key, {})
            edits = group.setdefault(ext, [])
            try:
                need(isinstance(edit,list) and len(edit)==3 and all(isinstance(x,str) for x in edit),
                     "Use [id, original, replacement]")
                ident,old,new = edit
                need(ident in index and old and old!=new,"Missing ID or empty change")
                left,right = index[ident]
                needle = old.encode("utf8")
                start = buf.find(needle,left,right)
                need(start>=0 and buf.find(needle,start+1,right)<0,"Missing or ambiguous text in "+ident)
                end = start+len(needle)
                # An ancestor's ID is not permission to modify a named descendant.
                need(not any(left<a and b<=right and a<end and start<b for a,b in index.values()),
                     "Select the innermost object ID")
                edits.append((start,end,edit))
            except ValueError as exc:
                hold(key, f"{ext} #{number} {exc}")
    for key,group in groups.items():
        if set(group)!=set(sources):hold(key,"Missing companion format")
        for ext,edits in group.items():
            buf,tree=sources[ext][2],sources[ext][4]
            patched=buf
            try:
                for start,end,edit in sorted(edits,reverse=True):
                    patched=patched[:start]+edit[2].encode("utf8")+patched[end:]
                spans(patched)
                need(structure(patched)==tree, "Unexpected structure or endpoint change")
            except (ET.ParseError,ValueError,expat.ExpatError) as exc:
                hold(key,str(exc))
    for ext in sources:
        regions=sorted((l,r,key) for key,g in groups.items() for l,r,_ in g.get(ext,[]))
        for i,(l,r,key) in enumerate(regions):
            for left,right,other in regions[i+1:]:
                if left>=r:break
                hold(key,"Overlapping changes in "+ext)
                if key!=other:hold(other,"Overlapping changes in "+ext)
    accepted=[key for key in groups if key not in failures]
    record["pending"]=[dict(group=k,reasons=v) for k,v in failures.items()]
    record["applied_groups"]=accepted
    record["status"]="blocked" if not accepted else "partial" if failures else "complete"
    # Write to a sibling staging directory; the advertised directory appears only
    # once all formats and checksums have passed.
    stage=dest.with_name(".incomplete-"+uuid4().hex)
    stage.mkdir(parents=True)
    if accepted:
        for ext,(item,src,buf,index,tree) in sources.items():
            out=stage/(("draft" if failures else "figure")+ext)
            todo=[edit for key in accepted for _,_,edit in groups[key][ext]]
            change=patch(src,out,todo)
            need(change["original_sha256"]==item["sha256"],"Source drift")
            need(structure(out.read_bytes())==tree, "Unexpected structure or endpoint change")
            record["changes"].append(change)
    for item,src,*_ in sources.values():
        need(digest(src)==item["sha256"],"Original changed during edit")
    (stage/"changes.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf8")
    stage.rename(dest)
    return record


def compare(before, after, boxes):
    from PIL import Image, ImageChops
    def pixels(path):
        with Image.open(path) as im:
            return im.convert("RGBA")
    a,b = pixels(before),pixels(after)
    need(a.size == b.size, "Preview sizes differ")
    channels = ImageChops.difference(a,b).split()
    diff = channels[0]
    for channel in channels[1:]:
        diff = ImageChops.lighter(diff,channel)
    mask = diff.point(lambda v: 255 if v else 0)
    count = mask.histogram()[255]
    need(count > 0, "No visible edit in preview")
    need(boxes, "Supply approved pixel regions")
    for box in boxes:
        x,y,r,s = box
        need(all(type(v) is int for v in box) and 0 <= x < r <= a.width and
             0 <= y < s <= a.height, "Region outside preview")
        need(mask.crop(box).getbbox(), "No change inside requested region")
    for box in boxes:
        mask.paste(0,box)
    need(mask.getbbox() is None, "Change outside approved regions "+str(mask.getbbox()))
    return dict(before=digest(before), after=digest(after), changed_pixels=count,
                changed_box=diff.getbbox(), regions=boxes, outside=0)


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "apply":
        result = apply(*args)
    elif mode == "compare":
        old, new, boxes = args
        result = compare(old, new, json.loads(Path(boxes).read_text(encoding="utf-8-sig")))
    else:
        raise SystemExit("Use apply PLAN OUT or compare OLD.png NEW.png BOXES.json")
    print(json.dumps(result,ensure_ascii=False))
    if result.get('status')=='blocked':sys.exit(1)
