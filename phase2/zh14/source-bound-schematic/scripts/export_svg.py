"""Optional real SVG exports. Requires cairosvg and Pillow; never fabricates files."""
import io
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python export_svg.py INPUT.svg OUTPUT_DIR")
    source = Path(sys.argv[1]).read_bytes()
    if b"<!DOCTYPE" in source.upper() or b"<!ENTITY" in source.upper():
        raise ValueError("External entities are not supported")
    root = ET.fromstring(source)
    for node in root.iter():
        for name, value in node.attrib.items():
            if name.rsplit('}', 1)[-1] == 'href' and not value.startswith('#'):
                raise ValueError("External resources must be resolved and reviewed before export")
            if 'url(' in value.lower() and 'url(#' not in value.lower():
                raise ValueError("External CSS resources are not supported")
        if node.tag.rsplit('}', 1)[-1] in ('script', 'foreignObject', 'style'):
            raise ValueError("Unsupported active/CSS content")
    try:
        import cairosvg
        from PIL import Image
    except ImportError as exc:
        raise SystemExit("Export unavailable: install/provide CairoSVG and Pillow or use another real renderer") from exc
    png = cairosvg.svg2png(bytestring=source)
    pdf = cairosvg.svg2pdf(bytestring=source)
    with Image.open(io.BytesIO(png)) as image:
        image.load()
        if min(image.size) <= 0:
            raise ValueError("Invalid raster dimensions")
    if not pdf.startswith(b'%PDF-'):
        raise ValueError("Invalid PDF output")
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    (out / 'figure.png').write_bytes(png)
    (out / 'figure.pdf').write_bytes(pdf)
    print("Exported PNG/PDF; visually inspect both, including fonts, before delivery")

if __name__ == '__main__':
    main()
