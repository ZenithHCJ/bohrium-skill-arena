"""Guarded local edits to uncompressed UTF-8 SVG and draw.io originals."""
import hashlib
from pathlib import Path
from xml.parsers import expat


def spans(data):
    parser = expat.ParserCreate()
    stack, positions = [], {}
    def begin(tag, attrs):
        start = parser.CurrentByteIndex
        key = attrs.get('id')
        if key is not None:
            if key in positions:
                raise ValueError('Duplicate id '+key)
            positions[key] = None
        stack.append((key,start))
    def end(tag):
        key,start = stack.pop()
        if key is not None:
            stop = parser.CurrentByteIndex
            # Permit the unambiguous text sentinel >old< without exposing the
            # closing tag or the next element after a self-closing node.
            if data.startswith(b'</', stop) and not data[start:stop].rstrip().endswith(b'/>'):
                stop += 1
            positions[key] = (start, stop)
    def reject(*args):
        raise ValueError('Unsupported XML entity declaration')
    parser.EntityDeclHandler = reject
    parser.StartElementHandler = begin
    parser.EndElementHandler = end
    parser.Parse(data, True)
    return positions


def patch(source, output, edits):
    """edits = [(id, exact fragment, replacement), ...]. Scope each fragment tightly."""
    source, output = Path(source), Path(output)
    raw = source.read_bytes()
    before = spans(raw)
    positions = []
    for key, old, new in edits:
        if not old or old == new:
            raise ValueError('Empty edit')
        a,b = before[key]
        old = old.encode('utf8')
        if raw[a:b].count(old) != 1 or raw.find(old,raw.find(old,a,b)+1,b)>=0:
            raise ValueError('Missing or ambiguous fragment in '+key)
        start = raw.index(old,a,b)
        positions.append((start,start+len(old),new.encode('utf8')))
    if not positions:
        raise ValueError('Specify at least one change')
    result = raw
    limit = len(raw)
    for a,b,new in sorted(positions,reverse=True):
        if b>limit:
            raise ValueError('Overlapping edits')
        result = result[:a]+new+result[b:]
        limit = a
    if list(spans(result)) != list(before):
        raise ValueError('Object IDs changed')
    with output.open('xb') as handle:
        handle.write(result)
    return dict(file=output.name, edits=edits, original_sha256=hashlib.sha256(raw).hexdigest(),
                revised_sha256=hashlib.sha256(result).hexdigest(), changed_spans=len(positions))
