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


def apply(plan, dest):
    plan, dest = Path(plan), Path(dest)
    req = json.loads(plan.read_text(encoding="utf-8-sig"))
    entries = req["files"]
    need(entries and req["request"].strip(), "Describe the requested change")
    seen = set()
    for item in entries:
        src = plan.parent / item["source"]
        ext = src.suffix.lower()
        need(ext in {".svg", ".drawio"} and ext not in seen, "Provide one original per format")
        seen.add(ext)
        need(digest(src) == item["sha256"], "Original changed since review")
        need(item["edits"], "Empty edit list")
    dest.mkdir(parents=True, exist_ok=False)
    record = dict(request=req["request"], changes=[], preview="pending")
    for item in entries:
        src = plan.parent / item["source"]
        dst = dest / ("figure" + src.suffix.lower())
        change = patch(src, dst, item["edits"])
        need(change["original_sha256"] == item["sha256"], "Source drift")
        def structure(p):
            return [(e.tag, e.get("id"), e.get("parent"), e.get("source"), e.get("target"))
                    for e in ET.parse(p).iter()]
        need(structure(src) == structure(dst), "Unexpected structure or endpoint change")
        record["changes"].append(change)
    (dest / "changes.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8")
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
