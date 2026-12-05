"""Validate and render evidence-linked notes, preserving source chapter order."""
import argparse
from evidence import read, write, audit_claims, index_corpus
from pathlib import Path

FIELDS = ('question', 'data', 'method', 'findings', 'limitations')


def build(corpus, notes):
    records = notes.get('records', [])
    report = audit_claims(corpus, records)
    index, _ = index_corpus(corpus)
    section_order = list(dict.fromkeys((sid, b.get('section','Unclassified')) for (sid,_), b in index.items()))
    for sid in dict.fromkeys(key[0] for key in index):
        for category in FIELDS:
            if not any(r.get('source_id') == sid and r.get('category') == category for r in records):
                report['errors'].append({'code':'missing_card_field','source_id':sid,'field':category})
    for r in records:
        if r.get('category') not in FIELDS:
            report['errors'].append({'code':'unknown_note_category','id':r.get('id')})
        if (r.get('source_id'),r.get('section')) not in section_order:
            report['errors'].append({'code':'unknown_source_section','id':r.get('id')})
        if any(e.get('source_id') != r.get('source_id') for e in r.get('evidence',[])):
            report['errors'].append({'code':'cross_source_note','id':r.get('id')})
    lines = ['# Evidence-linked notes', '']
    for sid, section in section_order:
        group = [r for r in records if r.get('source_id') == sid and r.get('section') == section]
        lines += [f'## {sid} — {section}', '']
        if not group: lines += ['No note extracted for this section; review coverage.', '']
        for r in group:
            lines += [f"- [{r.get('id')}] **{r.get('category')}** ({r.get('status','supported')}): {r.get('text')}"]
            for ref in r.get('evidence',[]):
                lines += [f"  - {ref['source_id']}:{ref['paragraph_id']} — {ref.get('quote','')}"]
        lines += ['']
    report['valid'] = not report['errors']
    report['section_coverage'] = [
        {'source_id':sid,'section':section,'record_ids':[r.get('id') for r in records if r.get('source_id')==sid and r.get('section')==section]}
        for sid,section in section_order]
    report['review_required'] = [{'code':'section_without_notes',**row} for row in report['section_coverage'] if not row['record_ids']]
    report['cards'] = {sid:{category:[r for r in records if r.get('source_id')==sid and r.get('category')==category] for category in FIELDS} for sid in dict.fromkeys(k[0] for k in index)}
    return report, '\n'.join(lines)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('corpus');p.add_argument('notes');p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report,text=build(read(a.corpus),read(a.notes));write(out/'audit.json',report);(out/'notes.md').write_text(text,encoding='utf8')
    return 0 if report['valid'] else 1


if __name__=='__main__':raise SystemExit(main())
