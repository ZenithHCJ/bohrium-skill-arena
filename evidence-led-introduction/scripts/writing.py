"""Audit claim maps or method parameter inventories before rendering editable prose."""
import argparse
from pathlib import Path
from evidence import read, write, audit_claims, index_corpus, check_refs


def check_intro(corpus,data):
    records=data.get('records',[]);report=audit_claims(corpus,records)
    index,_=index_corpus(corpus)
    for section in ('background','related_work','gap','contribution'):
        if not any(r.get('role')==section for r in records):report['errors'].append({'code':'missing_section','section':section})
    ids={r.get('id') for r in records}
    by_id={r.get('id'):r for r in records}
    for r in records:
        if r.get('role')=='gap' and (not r.get('derived_from') or any(x not in ids for x in r['derived_from'])):
            report['errors'].append({'code':'unsupported_gap_derivation','id':r.get('id')})
        if r.get('role')=='gap' and any(x==r.get('id') or by_id.get(x,{}).get('role') not in ('background','related_work') for x in r.get('derived_from',[])):
            report['errors'].append({'code':'circular_or_nonliterature_gap','id':r.get('id')})
        if r.get('role')=='related_work' and not r.get('comparison_group'):
            report['errors'].append({'code':'missing_comparison_group','id':r.get('id')})
        if r.get('role')=='contribution' and not r.get('own_work_evidence'):
            report['errors'].append({'code':'contribution_without_own_work','id':r.get('id')})
        elif r.get('role')=='contribution':
            report['errors']+=check_refs(r['own_work_evidence'],index,r.get('id'))
    report['valid']=not report['errors'];return report


def check_methods(corpus,data):
    records=data.get('records',[]);report=audit_claims(corpus,records)
    for section in ('steps','settings','parameters','data','controls','reproducibility_limits'):
        if not any(r.get('category')==section for r in records):report['errors'].append({'code':'missing_methods_category','category':section})
    values={}
    for r in records:
        if r.get('category')!='parameters':continue
        for field in ('name','value','unit','run_id','phase','target'):
            if field not in r:report['errors'].append({'code':'missing_parameter_field','id':r.get('id'),'field':field})
        if r.get('status','supported')=='supported' and r.get('value') is None:
            report['errors'].append({'code':'supported_parameter_without_value','id':r.get('id')})
        if r.get('status') in ('not_reported','unreadable','not_applicable') and r.get('value') is not None:
            report['errors'].append({'code':'missing_parameter_has_value','id':r.get('id')})
        key=(r.get('name'),r.get('run_id'),r.get('phase'),r.get('target'))
        values.setdefault(key,[]).append(r)
    for key,rows in values.items():
        distinct={(str(r.get('value')),str(r.get('unit'))) for r in rows}
        if len(distinct)>1 and any(r.get('status')!='conflict' for r in rows):
            report['errors'].append({'code':'unresolved_parameter_conflict','key':list(key),'ids':[r['id'] for r in rows]})
    report['valid']=not report['errors'];return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['intro','methods']);p.add_argument('corpus');p.add_argument('draft');p.add_argument('--out',required=True)
    a=p.parse_args();data=read(a.draft);report=(check_intro if a.mode=='intro' else check_methods)(read(a.corpus),data)
    write(a.out,report);return 0 if report['valid'] else 1


if __name__=='__main__':raise SystemExit(main())
