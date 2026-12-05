"""Check a normalized bibliography and renumber explicit symbolic citations safely."""
import argparse
from collections import Counter
import re
from evidence import read, write, norm


def doi(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', str(value).strip(), flags=re.I).casefold()


def process(data):
    errors, review, records = [], [], {}
    for ref in data.get('references', []):
        rid = ref.get('id')
        if not rid or rid in records:
            errors.append({'code':'duplicate_or_missing_reference_id','id':rid})
        records[rid] = ref
        for field in ('title','authors','year'):
            if not ref.get(field): review.append({'code':'missing_metadata','id':rid,'field':field})
        if not ref.get('verification'):
            review.append({'code':'source_not_verified','id':rid})
    groups = {}
    for rid, ref in records.items():
        if ref.get('doi'): groups.setdefault(doi(ref['doi']), []).append(rid)
    for key, ids in groups.items():
        if len(ids)>1:
            titles={norm(records[x].get('title','')).casefold() for x in ids}
            years={str(records[x].get('year','')) for x in ids}
            review.append({'code':'duplicate_doi_conflict' if len(titles)>1 or len(years)>1 else 'duplicate_doi_candidate', 'ids':ids,'doi':key})
    aliases = data.get('confirmed_aliases', {})
    for old, new in aliases.items():
        if old not in records or new not in records or old == new or new in aliases:
            errors.append({'code':'invalid_alias','from':old,'to':new})
        if not data.get('merge_reasons', {}).get(old):
            errors.append({'code':'missing_merge_reason','from':old})
    text=data.get('manuscript',''); order=[]; occurrences=[]
    pattern=re.compile(r'\[@([^\]\n]+)\]')

    def number_of(key):
        return str(order.index(key)+1)

    def replace_site(keys,start,end,original):
        resolved=[]
        for key in keys:
            target=aliases.get(key,key)
            if target not in records:
                errors.append({'code':'unknown_citation','id':key,'offset':start});continue
            if target not in order:order.append(target)
            resolved.append(target)
        occurrences.append({'original_span':[start,end],'original':original, 'reference_ids':resolved})
        replacement='['+', '.join(number_of(k) for k in dict.fromkeys(resolved))+']'
        if not resolved:
            errors.append({'code':'citation_resolves_to_no_reference','span':[start,end]})
        return replacement

    def replace(match):
        return replace_site([k.strip().removeprefix('@') for k in match[1].split(';')],match.start(),match.end(),match[0])
    if 'citation_sites' in data:
        # Explicit locations avoid treating scientific bracket expressions as citations.
        sites=data['citation_sites'];cursor=0;pieces=[]
        if not isinstance(sites,list):
            errors.append({'code':'invalid_citation_sites'});sites=[]
        for site in sites:
            if not isinstance(site,dict):errors.append({'code':'invalid_citation_site'});continue
            start,end=site.get('start'),site.get('end');keys=site.get('reference_ids')
            if type(start) is not int or type(end) is not int or not (cursor<=start<end<=len(text)):
                errors.append({'code':'invalid_or_overlapping_citation_span'});continue
            if site.get('original')!=text[start:end] or not isinstance(keys,list) or not keys or not all(isinstance(k,str) and k for k in keys):
                errors.append({'code':'citation_site_source_mismatch','offset':start});continue
            pieces.extend([text[cursor:start],replace_site(keys,start,end,text[start:end])]);cursor=end
        pieces.append(text[cursor:]);revised=''.join(pieces)
    else:
        revised=pattern.sub(replace,text)
    offset=0
    for occurrence in occurrences:
        start,end=occurrence['original_span']
        # Reconstruct the replacement from the occurrence itself so two identical
        # source spans cannot overwrite each other through a shared index.
        linked=occurrence['reference_ids']
        replacement='['+', '.join(number_of(k) for k in dict.fromkeys(linked))+']' if linked else occurrence['original']
        occurrence['replacement']=replacement
        occurrence['revised_span']=[start+offset,start+offset+len(replacement)]
        offset+=len(replacement)-(end-start)
    if re.search(r'\[@',pattern.sub('',text)):
        errors.append({'code':'malformed_citation_marker'})
    if not occurrences and records:review.append({'code':'no_symbolic_citations_found'})
    uncited=[x for x in records if x not in order and x not in aliases]
    if errors:
        for occurrence in occurrences:
            occurrence.pop('revised_span',None)
            occurrence['replacement_applied']=False
    # Never claim a particular bibliographic standard: retain normalized records for a CSL renderer.
    return {'valid':not errors,'errors':errors,'review_required':review,
            'manuscript':revised if not errors else text, 'changes_applied':not errors,
            'number_map':{rid:i+1 for i,rid in enumerate(order)},
            'ordered_references':[records[rid] for rid in order], 'uncited_ids':uncited,
            'citation_occurrences':occurrences,
            'scope':'Explicit symbolic markers or verified citation_sites only. No automatic DOI network verification or claim entailment; output is not a certified citation style.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('--out',required=True)
    a=p.parse_args();result=process(read(a.input));write(a.out,result);return 0 if result['valid'] else 1


if __name__=='__main__':raise SystemExit(main())
