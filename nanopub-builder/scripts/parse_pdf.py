"""Evidence-first scientific PDF extraction; no model or network dependency."""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import time


from layout_tools import ordered_layout, table_structure, document_structure, line_rows, bbox, text_and_spans


def ocr_words(page, out, lang, timeout):
    exe = shutil.which('tesseract')
    if not exe:
        return [], 'tesseract_unavailable'
    preview = page.to_image(resolution=180).original.convert('RGB')
    image_path = out / f'ocr-page-{page.page_number}.png'
    preview.save(image_path)
    proc = subprocess.run([exe, str(image_path), 'stdout', '-l', lang, '--psm', '3', 'tsv'],
                          capture_output=True, timeout=timeout, encoding='utf-8', errors='replace')
    if proc.returncode:
        return [], 'tesseract_failed: ' + proc.stderr[-350:]
    sx, sy = page.width / preview.width, page.height / preview.height
    result = []
    for item in csv.DictReader(io.StringIO(proc.stdout), delimiter='\t'):
        text = item.get('text', '').strip()
        if item.get('level') != '5' or not text:
            continue
        x, y, w, h = [int(item[k]) for k in ('left', 'top', 'width', 'height')]
        result.append({'text': text, 'x0': x*sx, 'x1': (x+w)*sx, 'top': y*sy,
                       'bottom': (y+h)*sy, 'size': h*sy, 'ocr_confidence': float(item['conf'])})
    return result, 'ocr_requires_visual_verification'


def extract(path, out, max_pages=80, budget=120, ocr=False, lang='eng', previews=(), wanted_pages=None):
    started = time.monotonic()
    out.mkdir(parents=True, exist_ok=True)
    result = {'schema_version': 2, 'source': path.name, 'source_sha256': None, 'status': 'failed',
              'page_count': 0, 'processed_pages': 0, 'pages': [], 'warnings': []}
    try:
        import pdfplumber
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        result['source_sha256'] = digest.hexdigest()
        with pdfplumber.open(path) as doc:
            result['page_count'] = len(doc.pages)
            selected=sorted(set(wanted_pages)) if wanted_pages is not None else list(range(1,len(doc.pages)+1))
            if not selected or any(n<1 or n>len(doc.pages) for n in selected):
                raise ValueError('requested pages are empty or outside the physical PDF page range')
            result['requested_pages']=selected
            if len(selected) > max_pages:
                result['warnings'].append('page_limit: only first %s requested pages processed' % max_pages)
            if wanted_pages is not None and len(selected)<len(doc.pages):
                result['warnings'].append('selected_page_scope: omitted pages were not examined')
            for number in selected[:max_pages]:
                p=doc.pages[number-1]
                if time.monotonic() - started > budget:
                    result['warnings'].append('processing_time_limit')
                    break
                page = {'page': p.page_number, 'width': p.width, 'height': p.height,
                        'method': 'text_layer', 'lines': [], 'tables': [], 'images': [],
                        'glyphs': [], 'warnings': []}
                result['pages'].append(page)
                try:
                    words = p.extract_words(x_tolerance=2, y_tolerance=3, keep_blank_chars=False,
                                            extra_attrs=['size','fontname'])
                    if sum(len(w['text']) for w in words) < 15:
                        page['warnings'].append('little_or_no_text_layer: may_be_scan_or_blank')
                        if ocr:
                            words, warning = ocr_words(p, out, lang, max(1, min(30, budget-(time.monotonic()-started))))
                            page['warnings'].append(warning)
                            page['method'] = 'ocr' if words else 'unreadable'
                    try:
                        detected=p.find_tables()
                        page['tables']=[table_structure(t,p.page_number,n) for n,t in enumerate(detected,1)]
                    except Exception as error:
                        page['warnings'].append('table_extraction_failed: '+type(error).__name__)
                    def in_table(word):
                        x,y=(word['x0']+word['x1'])/2,(word['top']+word['bottom'])/2
                        return any(t['bbox'][0]<=x<=t['bbox'][2] and t['bbox'][1]<=y<=t['bbox'][3] for t in page['tables'])
                    rotated_words=[w for w in words if w.get('upright') is False]
                    upright_words=[w for w in words if w.get('upright') is not False]
                    body_words=[w for w in upright_words if not in_table(w)]
                    table_words=[w for w in upright_words if in_table(w)]
                    page['lines'],page['column_cuts']=ordered_layout(body_words,p.width)
                    page['gutter_x']=page['column_cuts'][0] if len(page['column_cuts'])==1 else None
                    for row in line_rows(table_words):
                        text,markup,spans=text_and_spans(row)
                        page['lines'].append({'text':text,'formatted_text':markup,'spans':spans,'bbox':bbox(row),
                                              'words':row,'role':'table_text','size':statistics.median(w.get('size',0) for w in row),'column':None,'band':None})
                    for word in rotated_words:
                        page['lines'].append({'text':word['text'],'bbox':bbox([word]),'words':[word],'role':'rotated_text',
                                              'size':word.get('size',0),'column':None,'band':None})
                    page['source_word_count']=len(words)
                    page['indexed_word_count']=sum(len(line['words']) for line in page['lines'])
                    for n,line in enumerate(page['lines'],1):line.update(id=f'p{p.page_number}-l{n}',order=n)
                    if any(c.get('upright') is False for c in p.chars):
                        page['warnings'].append('rotated_text_requires_visual_verification')
                    # Keep glyph positions for formula verification rather than inventing LaTeX.
                    page['glyphs'] = [{k: c.get(k) for k in ('text', 'x0', 'top', 'x1', 'bottom', 'size', 'fontname')}
                                      for c in p.chars]
                    page['images'] = [{'bbox': [im[k] for k in ('x0', 'top', 'x1', 'bottom')]}
                                      for im in p.images]
                    if p.page_number in previews:
                        try:
                            p.to_image(resolution=120).save(out / f'page-{p.page_number}.png')
                        except Exception as error:
                            page['warnings'].append('preview_failed: ' + type(error).__name__)
                except Exception as error:
                    page['warnings'].append('page_extraction_failed: ' + type(error).__name__ + ': ' + str(error)[:250])
                finally:
                    p.close()
            result['processed_pages'] = len(result['pages'])
            result['status'] = 'extracted'
        # Preserve margin evidence; classify repetitions only at page margins.
        margins = collections.defaultdict(set)
        for page in result['pages']:
            for line in page['lines']:
                if line['bbox'][3] < page['height']*.075 or line['bbox'][1] > page['height']*.925:
                    key = re.sub(r'\d+', '#', line['text']).strip()
                    margins[key].add(page['page'])
        for page in result['pages']:
            for line in page['lines']:
                key = re.sub(r'\d+', '#', line['text']).strip()
                if len(margins[key]) >= 2 and (line['bbox'][3] < page['height']*.075 or line['bbox'][1] > page['height']*.925):
                    line['role'] = 'repeated_margin_candidate'
            if page['warnings']:
                result['status'] = 'partial'
        if result['warnings']:
            result['status'] = 'partial'
        if not result['pages']:
            result['status'] = 'failed'
            result['warnings'].append('no_pages_processed')
    except Exception as error:
        result['warnings'].append(type(error).__name__ + ': ' + str(error)[:350])
    result['elapsed_seconds'] = round(time.monotonic()-started, 3)
    (out/'index.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    structure=document_structure(result['pages'])
    structure.update(source_sha256=result['source_sha256'],status=result['status'])
    (out/'structure.json').write_text(json.dumps(structure,ensure_ascii=False,indent=2),encoding='utf8')
    summary={k:result[k] for k in ('schema_version','source','source_sha256','status','page_count','processed_pages','warnings','elapsed_seconds')}
    summary['page_inventory']=[{'page':p['page'],'method':p['method'],'lines':len(p['lines']),'tables':len(p['tables']),
                                'images':len(p['images']),'column_cuts':p.get('column_cuts',[]),'warnings':p['warnings']} for p in result['pages']]
    summary['sections']=structure['sections']
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    md = [f'# {path.name}', '', 'Extraction status: ' + result['status'], '']
    for page in result['pages']:
        md += [f"## Physical page {page['page']}", '']
        for line in page['lines']:
            if line['role'] not in ('repeated_margin_candidate','table_text','rotated_text'):
                md += [f"[{line['id']}] {line['text']}", '']
        for table in page['tables']:
            md += [f"Table {table['id']} (raw cell matrix; nulls preserved):", '```json',
                   json.dumps(table['matrix'], ensure_ascii=False), '```', '']
            table_path=out/(table['id']+'.html')
            table_path.write_text(table['html'],encoding='utf8')
            md += [f"Merged-cell HTML: {table_path.name}", '']
        rotated=[line for line in page['lines'] if line['role']=='rotated_text']
        if rotated:
            md += ['Rotated source fragments (separate from body; inspect page before interpreting):', '']
            md += [f"[{line['id']}] {line['text']}" for line in rotated]
        md += ['Warning: '+w for w in page['warnings']]
    md += ['Warning: '+w for w in result['warnings']]
    (out/'reading.md').write_text('\n'.join(md), encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--max-pages', type=int, default=80)
    parser.add_argument('--budget-seconds', type=float, default=120)
    parser.add_argument('--ocr', action='store_true')
    parser.add_argument('--ocr-lang', default='eng')
    parser.add_argument('--preview-pages', default='')
    parser.add_argument('--pages', default='',help='Physical pages/ranges, e.g. 2,4-6. Omitted pages remain explicitly outside scope.')
    args = parser.parse_args()
    if args.max_pages < 1 or args.budget_seconds <= 0:
        parser.error('page and time limits must be positive')
    try:
        previews = {int(x) for x in args.preview_pages.split(',') if x.strip()}
    except ValueError:
        parser.error('--preview-pages must contain comma-separated integers')
    selected=None
    if args.pages:
        try:
            selected=set()
            for part in args.pages.split(','):
                bounds=[int(x) for x in part.strip().split('-')]
                if len(bounds)==1:selected.add(bounds[0])
                elif len(bounds)==2 and 0<bounds[0]<=bounds[1]:selected.update(range(bounds[0],bounds[1]+1))
                else:raise ValueError()
        except ValueError:parser.error('--pages must contain positive physical page numbers or increasing ranges')
    result = extract(args.pdf, args.out, args.max_pages, args.budget_seconds, args.ocr, args.ocr_lang, previews,selected)
    print(json.dumps({k: result[k] for k in ('status', 'page_count', 'processed_pages', 'warnings')}, ensure_ascii=False))
    return 2 if result['status'] == 'failed' else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
