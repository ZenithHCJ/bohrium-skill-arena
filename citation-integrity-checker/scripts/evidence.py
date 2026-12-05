"""Local evidence validation. Python 3.10+, standard library; no model/API calls."""
import argparse
import hashlib
import json
import re
from pathlib import Path

# Unicode variants that a PDF/HTML pipeline may substitute without changing meaning.
_DASHES = str.maketrans({'\u2010': '-', '\u2011': '-', '\u2012': '-', '\u2013': '-', '\u2014': '-', '\u2212': '-'})
_QUOTES = str.maketrans({'\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"', '\u00a0': ' '})
_ELLIPSIS = str.maketrans({'\u2026': '...'})


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def norm(value):
    return re.sub(r'\s+', ' ', str(value)).strip()


def fold(value):
    """Whitespace + typographic fold used ONLY for locator matching.

    Digits, signs, case and scientific symbols are preserved, so a quote that
    changes a value still fails. The fold covers the substitutions that PDF
    text extraction routinely introduces (dash variants, smart quotes, nbsp).
    """
    return norm(str(value).translate(_DASHES).translate(_QUOTES).translate(_ELLIPSIS))


def index_corpus(corpus):
    index, errors, source_ids = {}, [], set()
    for source in corpus.get('sources', []):
        sid = source.get('source_id')
        if not sid or sid in source_ids:
            errors.append({'code': 'missing_or_duplicate_source_id', 'source_id': sid})
        source_ids.add(sid)
        for block in source.get('blocks', []):
            pid = block.get('paragraph_id')
            key = (sid, pid)
            if not pid or key in index:
                errors.append({'code': 'missing_or_duplicate_paragraph_id', 'source_id': sid, 'paragraph_id': pid})
            if not isinstance(block.get('text'), str) or not block.get('text', '').strip():
                errors.append({'code': 'empty_source_text', 'source_id': sid, 'paragraph_id': pid})
            index[key] = block
    if not index:
        errors.append({'code': 'empty_corpus'})
    return index, errors


def check_refs(refs, index, owner):
    errors = []
    if not refs:
        return [{'code': 'missing_evidence', 'id': owner}]
    for ref in refs:
        key = (ref.get('source_id'), ref.get('paragraph_id'))
        block = index.get(key)
        quote = fold(ref.get('quote', ''))
        if block is None:
            errors.append({'code': 'unknown_anchor', 'id': owner, 'anchor': list(key)})
        elif not quote or quote not in fold(block.get('text', '')):
            suggestion = 'quote_not_in_source'
            raw = norm(ref.get('quote', ''))
            if raw and raw in norm(block.get('text', '')):
                suggestion = 'quote_matches_only_after_typographic_fold'
            errors.append({'code': suggestion, 'id': owner, 'anchor': list(key)})
        elif 'page' in ref and ref['page'] != block.get('page'):
            errors.append({'code': 'unsupported_page_number', 'id': owner, 'anchor': list(key)})
    return errors


def audit_claims(corpus, records):
    index, errors = index_corpus(corpus)
    if not records:
        errors.append({'code': 'no_records'})
    seen = set()
    for record in records:
        rid = record.get('id')
        if not rid or rid in seen:
            errors.append({'code': 'missing_or_duplicate_record_id', 'id': rid})
        seen.add(rid)
        if not record.get('text'):
            errors.append({'code': 'empty_claim', 'id': rid})
        if record.get('status', 'supported') in ('supported', 'inference', 'conflict'):
            errors += check_refs(record.get('evidence', []), index, rid)
        elif record.get('status') not in ('not_reported', 'unreadable', 'not_applicable'):
            errors.append({'code': 'unknown_status', 'id': rid})
    return {'valid': not errors, 'records_checked': len(records), 'errors': errors,
            'scope': 'Checks anchor existence and quote fidelity, NOT scientific entailment. Agent must review meaning.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('audit'); a.add_argument('corpus'); a.add_argument('records'); a.add_argument('--out', required=True)
    a = sub.add_parser('index-text'); a.add_argument('input'); a.add_argument('--source-id', required=True); a.add_argument('--out', required=True)
    args = p.parse_args()
    if args.command == 'audit':
        records = read(args.records)
        report = audit_claims(read(args.corpus), records if isinstance(records, list) else records['records'])
        write(args.out, report)
        return 0 if report['valid'] else 1
    path = Path(args.input)
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    blocks = [{'paragraph_id': f'local-p{i}', 'text': b.strip(), 'locator_kind': 'generated_text_paragraph'}
              for i, b in enumerate(re.split(r'\n\s*\n', text), 1) if b.strip()]
    write(args.out, {'sources': [{'source_id': args.source_id, 'path': str(path),
                                 'sha256': hashlib.sha256(raw).hexdigest(), 'blocks': blocks}]})
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
