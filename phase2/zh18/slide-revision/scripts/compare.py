"""Check a scoped edit against a predeclared page list."""
import sys,json,hashlib
from pathlib import Path
from pptx import Presentation
from PIL import Image,ImageChops
from lxml import etree
def sig(s):
    c=etree.tostring(s._element,method='c14n')
    notes=s.notes_slide.notes_text_frame.text if s.has_notes_slide else None
    media=sorted((r.reltype,hashlib.sha256(r.target_part.blob).hexdigest()) for r in s.part.rels.values() if not r.is_external and r.reltype.endswith(('/image','/chart')))
    return hashlib.sha256(c).hexdigest(),notes,media
a,b,allowed,*folders=sys.argv[1:]
a,b=Presentation(a),Presentation(b)
allowed=set(map(int,allowed.split(',')))
if len(a.slides)!=len(b.slides):raise ValueError('page count changed')
changed=set()
for i,(x,y) in enumerate(zip(a.slides,b.slides),1):
    delta=sig(x)!=sig(y)
    rect=None
    if folders:
        old,new=[Image.open(Path(f)/(str(i)+'.png')).convert('RGB') for f in folders]
        if old.size!=new.size:raise ValueError('page size changed')
        rect=ImageChops.difference(old,new).getbbox()
    if delta or rect:changed.add(i)
    print(json.dumps(dict(page=i,xml_notes_or_media=delta,changed_pixels_box=rect)))
if changed!=allowed:raise ValueError('Inspect page set '+str(changed^allowed))
