"""Render and verify a reviewed ledger, optionally with one alias edit."""
import argparse
import json
import uuid
from pathlib import Path
import pathway
import check_export


def run(model, layout, archive, output, rename=None):
    pathway.require(not output.exists(), "Choose a new output path")
    refs = check_export.verify_sources(model, archive) if archive else None
    pathway.validate(model, layout)
    jobs = [('original', None)]
    if rename:
        key, old, new = rename
        patch = dict(base=pathway.digest([model, layout]),
                     changes=[dict(id=key, field='label', before=old, after=new)])
        pathway.revise(model, layout, patch)
        jobs.append(('revised', patch))
    output.parent.mkdir(parents=True, exist_ok=True)
    # Inherit workspace ACLs on Windows. Leave failed drafts separate for diagnosis.
    root = output.with_name('.' + output.name + '.partial-' + uuid.uuid4().hex)
    root.mkdir()
    try:
        report = dict(verified_records=refs, versions={})
        for name, patch in jobs:
            folder = root / name
            pathway.render(model, layout, folder, patch)
            report['versions'][name] = check_export.verify_delivery(folder, model, layout, patch)
        def write(name, data):
            (root / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
        write('base-layout.json', layout)
        if rename:
            write('changes.json', patch)
        write('verification.json', report)
        root.rename(output)
    except Exception as error:
        raise RuntimeError(f"Delivery failed. Inspect draft {root}: {error}") from error
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('model', type=Path)
    p.add_argument('archive', help='source folder or - to skip source verification')
    p.add_argument('output', type=Path)
    p.add_argument('--layout', type=Path)
    p.add_argument('--rename', nargs=3, metavar=('ID','OLD','NEW'))
    args = p.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    model = read(args.model)
    layout = read(args.layout) if args.layout else pathway.arrange(model)
    print(json.dumps(run(model, layout, None if args.archive == '-' else args.archive,
                         args.output, args.rename)))
