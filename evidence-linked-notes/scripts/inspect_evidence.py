"""Read a bounded slice of an extracted index instead of flooding Agent context."""
import argparse
import json
from pathlib import Path


def inspect(data, pages=(), query='', ids=(), limit=30, tables=False):
    hits=[];total=0
    for page in data.get('pages',[]):
        if pages and page['page'] not in pages:continue
        for line in page.get('lines',[]):
            if ids and line['id'] not in ids:continue
            if query and query.casefold() not in line['text'].casefold():continue
            total+=1
            if len(hits)<limit:
                hits.append({'page':page['page'],**{k:line[k] for k in ('id','text','bbox','role','formatted_text','spans') if k in line}})
    result={'source':data.get('source'),'source_sha256':data.get('source_sha256'),'extraction_status':data.get('status'),
            'matches':hits,'total_matches':total,'truncated':total>len(hits),'scope':'Exact extracted source text, not generated answers.'}
    if tables:
        selected_tables=[{'page':p['page'],**t} for p in data.get('pages',[]) if not pages or p['page'] in pages for t in p.get('tables',[])]
        result['tables']=selected_tables[:limit]
        result['total_tables']=len(selected_tables)
        result['tables_truncated']=len(selected_tables)>limit
        result['truncated']=result['truncated'] or result['tables_truncated']
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('index',type=Path);p.add_argument('--page',type=int,action='append',default=[]);p.add_argument('--search',default='');p.add_argument('--id',action='append',default=[]);p.add_argument('--limit',type=int,default=30);p.add_argument('--tables',action='store_true')
    a=p.parse_args()
    if not 1<=a.limit<=200:p.error('limit must be 1..200')
    result=inspect(json.loads(a.index.read_text(encoding='utf-8')),a.page,a.search,a.id,a.limit,a.tables)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
