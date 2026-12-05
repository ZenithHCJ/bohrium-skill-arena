"""Evidence-backed assertion/graph validation, actual queries and optional TriG export."""
import argparse
import hashlib
import json
import re
from evidence import read, write, index_corpus, check_refs
from pathlib import Path

RELATIONS = {'uses','compares_with','outperforms','supports','contradicts','associated_with','causes','measures','part_of','has_property'}


def audit(corpus, data, mode):
    index,errors=index_corpus(corpus)
    nodes={}; seen=set()
    if mode=='graph':
        source_ids={key[0] for key in index}
        if len(source_ids)<2:errors.append({'code':'fewer_than_two_independent_sources'})
        identities={}
        for source in corpus.get('sources',[]):
            for field in ('doi','sha256'):
                value=str(source.get(field) or source.get('metadata',{}).get(field) or '').strip().casefold()
                if field=='doi':value=re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',value)
                if value:
                    key=(field,value)
                    if key in identities and identities[key]!=source.get('source_id'):
                        errors.append({'code':'duplicate_source_identity','sources':[identities[key],source.get('source_id')],'field':field})
                    identities[key]=source.get('source_id')
        for node in data.get('nodes',[]):
            nid=node.get('id')
            if not nid or nid in nodes:errors.append({'code':'duplicate_or_missing_node','id':nid})
            nodes[nid]=node
            if not node.get('label') or not node.get('type'):errors.append({'code':'missing_node_definition','id':nid})
            errors+=check_refs(node.get('evidence',[]),index,nid)
        if not nodes:errors.append({'code':'no_nodes'})
    items=data.get('edges' if mode=='graph' else 'assertions',[])
    if not items:errors.append({'code':'no_relations'})
    for item in items:
        rid=item.get('id')
        if not rid or rid in seen:errors.append({'code':'duplicate_or_missing_relation','id':rid})
        seen.add(rid)
        for field in ('subject','predicate','object','conditions','evidence','confidence_basis'):
            if field not in item or item[field] is None or (field!='conditions' and not item[field]):
                errors.append({'code':'missing_relation_field','id':rid,'field':field})
        if item.get('predicate') not in RELATIONS and item.get('predicate') not in data.get('relation_definitions',{}):
            errors.append({'code':'undefined_relation','id':rid})
        errors+=check_refs(item.get('evidence',[]),index,rid)
        if mode=='graph' and (item.get('subject') not in nodes or item.get('object') not in nodes):
            errors.append({'code':'dangling_edge','id':rid})
        if mode=='nanopub' and not item.get('text'):errors.append({'code':'missing_assertion_text','id':rid})
    for merge in data.get('alignment_decisions',[]):
        if not merge.get('reason') or merge.get('decision') not in ('merge','keep_separate'):
            errors.append({'code':'undocumented_alignment','decision':merge})
    if mode=='graph':
        covered={ref.get('source_id') for node in nodes.values() for ref in node.get('evidence',[])}
        edge_sources={ref.get('source_id') for edge in items for ref in edge.get('evidence',[])}
        for sid in source_ids:
            if sid not in covered or sid not in edge_sources:errors.append({'code':'source_not_represented_in_graph','source_id':sid})
    return {'valid':not errors,'errors':errors,'scope':'Structural/source validation; scientific relation direction, atomicity and entailment require agent review.'}


def query(data, spec):
    allowed={'id','source_id','predicate','node_id'}
    unknown=set(spec)-allowed
    if unknown:raise ValueError('Unknown query fields: '+','.join(sorted(unknown)))
    if not any(k in spec for k in ('source_id','predicate','node_id')):raise ValueError('Query needs a filter')
    edges=[]
    for edge in data.get('edges',[]):
        if spec.get('predicate') and edge['predicate']!=spec['predicate']:continue
        if spec.get('node_id') and spec['node_id'] not in (edge['subject'],edge['object']):continue
        if spec.get('source_id') and not any(e['source_id']==spec['source_id'] for e in edge['evidence']):continue
        edges.append(edge)
    ids={e[k] for e in edges for k in ('subject','object')}
    return {'query':spec,'nodes':[n for n in data.get('nodes',[]) if n['id'] in ids], 'edges':edges,
            'status':'matches' if edges else 'no_supported_match',
            'interpretation':'No match means no recorded supported relation, not proof the relationship is false.'}


def uri(value):
    return '<urn:sha256:'+hashlib.sha256(str(value).encode()).hexdigest()+'>'


def trig(corpus, data):
    # Four named graphs per nanopublication. URNs are local stable IDs, not registered/trusty/public IDs.
    lines=['@prefix np: <http://www.nanopub.org/nschema#> .',
           '@prefix prov: <http://www.w3.org/ns/prov#> .',
           '@prefix dct: <http://purl.org/dc/terms/> .',
           '@prefix ex: <urn:research-evidence:> .','']
    sources={s['source_id']:s for s in corpus['sources']}
    for item in data['assertions']:
        base=hashlib.sha256(json.dumps(item,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        n,h,a,p,i=[uri(base+x) for x in ('','head','assertion','provenance','pubinfo')]
        lit=lambda v:json.dumps(v,ensure_ascii=False)
        lines += [f'{h} {{ {n} a np:Nanopublication ; np:hasAssertion {a} ; np:hasProvenance {p} ; np:hasPublicationInfo {i} . }}',
                  f'{a} {{ {a} ex:subject {lit(item["subject"])} ; ex:predicate {lit(item["predicate"])} ; ex:object {lit(item["object"])} ; ex:statement {lit(item["text"])} ; ex:conditions {lit(json.dumps(item["conditions"],ensure_ascii=False))} . }}', f'{p} {{']
        for ref in item['evidence']:
            eid=uri(ref['source_id']+'#'+ref['paragraph_id'])
            lines += [f'{a} prov:wasDerivedFrom {eid} .',
                      f'{eid} dct:source {lit(ref["source_id"])} ; ex:paragraph {lit(ref["paragraph_id"])} ; ex:quote {lit(ref["quote"])} .']
            metadata={k:v for k,v in sources[ref['source_id']].items() if k!='blocks'}
            lines.append(f'{eid} ex:sourceMetadata {lit(json.dumps(metadata,ensure_ascii=False,sort_keys=True))} .')
        lines.append(f'{a} ex:confidenceBasis {lit(item["confidence_basis"])} .')
        lines += ['}',f'{i} {{ {n} dct:description "Local unregistered export; source metadata remains in corpus.json." . }}','']
    return '\n'.join(lines)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['graph','nanopub']);p.add_argument('corpus');p.add_argument('data');p.add_argument('--out',required=True);p.add_argument('--trig',action='store_true')
    a=p.parse_args();corpus=read(a.corpus);data=read(a.data);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report=audit(corpus,data,a.mode)
    if a.mode=='graph':
        results=[]
        for spec in data.get('queries',[]):
            try:results.append(query(data,spec))
            except (ValueError,KeyError,TypeError) as e:report['errors'].append({'code':'invalid_query','message':str(e)})
        if len(results)<3:report['errors'].append({'code':'fewer_than_three_executed_queries'})
        write(out/'query-results.json',results)
    report['valid']=not report['errors'];write(out/'audit.json',report)
    if a.trig and a.mode=='nanopub' and report['valid']:(out/'nanopublications.trig').write_text(trig(corpus,data),encoding='utf8')
    return 0 if report['valid'] else 1


if __name__=='__main__':raise SystemExit(main())
