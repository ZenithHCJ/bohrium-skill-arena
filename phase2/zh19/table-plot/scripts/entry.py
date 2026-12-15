"""One local operation, one fresh directory. Never modify the input file."""
from pathlib import Path
import argparse, csv, hashlib, json, re, os, sys, math

def need(ok,why):
    if not ok: raise ValueError(why)

def digest(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()

def read(p):
    return Path(p).read_text(encoding='utf-8-sig')

def save(p,obj):
    Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def wrap_raw(s):
    return ' '.join(str(s).split())

def parser(what,figure=True):
    a=argparse.ArgumentParser(description=what)
    a.add_argument('input',type=Path)
    a.add_argument('-o','--out',type=Path,required=True,help='fresh or empty directory')
    a.add_argument('--case',type=Path,help='optional JSON with case_id and output_contract')
    if figure:a.add_argument('--title',help='Figure heading')
    return a

class Job:
    def __init__(self,args):
        self.a=args
        self.out=args.out.resolve()
        self.file=args.input.resolve()
        self.src={}
        self.r=dict(version='19.1',status='started',sources=[],uncertainty=[],changes=[],review=[],evidence=[],artifacts={})
        need(self.file.is_file(),'Check the source path')
        self.out.mkdir(parents=True,exist_ok=True)
        need(not any(self.out.iterdir()),'Use a fresh output directory. The original files are safe.')
        self.register(self.file)
    def register(self,p):
        p=Path(p).resolve()
        if p not in self.src:
            need(p.is_file(),'Source not found: '+p.name)
            self.src[p]=dict(id=len(self.src)+1,file=p.name,sha256=digest(p))
            self.r['sources'].append(self.src[p])
        return self.src[p]['id']
    def flag(self,where,issue):
        self.r['uncertainty'].append({'at':where,'issue':str(issue)})
    def record(self,at,**kw):
        self.r['evidence'].append(dict(at=at,**kw))
    def check_case(self):
        self.fields=[]
        if self.a.case:
            self.register(self.a.case)
            c=json.loads(read(self.a.case))
            need(isinstance(c,dict),'The case file must be a JSON object')
            if c.get('case_id') not in (None,''):self.r['case_id']=c['case_id']
            else:self.flag('case_id','Supply the identifier from the original task')
            t=c.get('output_contract',{})
            if not t:return
            self.r['review'].append('Compare field types, contents and filenames with the original task before delivery.')
            if isinstance(t,dict):
                if 'required' in t or 'required_fields' in t:
                    f=t.get('required',t.get('required_fields'))
                elif 'fields' in t:
                    f=t['fields']
                elif 'properties' in t or 'type' in t or '$schema' in t:
                    return  # Optional JSON Schema properties are not necessarily required.
                else:
                    f=list(t)
            else:f=t
            if isinstance(f,dict):f=[k for k,v in f.items() if not isinstance(v,dict) or v.get('required',True)]
            if isinstance(f,list):
                for spec in f:
                    if isinstance(spec,dict) and spec.get('required') is False:continue
                    key=spec.get('name') if isinstance(spec,dict) else spec
                    if not isinstance(key,str) or not key.strip():
                        self.flag('output_contract','Check the field declarations manually');continue
                    if key not in self.fields:self.fields.append(key)
            else:self.flag('output_contract','Check this output contract manually')
    def finish(self,failed=False):
        r=self.r
        for f,k in self.src.items():
            if not f.exists() or k['sha256']!=digest(f):self.flag(k['file'],'Input changed during processing')
        for p in sorted(self.out.iterdir()):
            if p.is_file() and p.name!='result.json':r['artifacts'][p.name]=digest(p)
        if getattr(self,'fields',None):
            missing=[k for k in self.fields if k not in r or r[k] is None]
            for k in missing:self.flag(k,'Supply this required field from the original task')
            r['contract_check']=dict(required=self.fields,missing=missing)
        r['status']='blocked' if failed else 'partial' if r['uncertainty'] else 'review_required' if r['review'] else 'complete'
        save(self.out/'result.json',r)
        print(json.dumps(dict(status=r['status'],files=list(r['artifacts']),issues=len(r['uncertainty'])),ensure_ascii=True))
        if failed:raise SystemExit(2)

def run(p,fn):
    a=p.parse_args()
    try:j=Job(a)
    except (OSError,ValueError) as e:p.error(str(e))
    try:
        j.check_case()
        fn(j)
    except Exception as e:
        j.flag('input',f'{type(e).__name__} {e}')
        print(repr(e),file=sys.stderr)
        j.finish(True)
    j.finish()
