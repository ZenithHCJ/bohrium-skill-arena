"""Compact brief translation, preflight and artifact checks for editable slides."""
import hashlib, json, math, re, zipfile
from pathlib import Path
from collections import Counter
from lxml import etree as ET
import deck as D
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.util import Pt

def need(b,s):
    if not b:raise ValueError(s)
def signature(x):return hashlib.sha256(ET.tostring(x._element,method='c14n')).hexdigest()
def notes(s):
    return s.notes_slide.notes_text_frame.text if s.has_notes_slide else ''
def workbook(path):
    with zipfile.ZipFile(path) as z:
        return sorted(hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('ppt/embeddings/'))
def tables(s):
    return [[[c.text for c in row.cells] for row in x.table.rows] for x in s.shapes if x.has_table]
def graphs(s):
    return [(str(x.chart.chart_type),[[str(r.name),list(r.values)] for r in x.chart.series]) for x in s.shapes if x.has_chart]
def choose(template,wanted):
    if isinstance(wanted,str):
        key=' '.join(wanted.split()).casefold()
        names=[' '.join(l.name.split()).casefold() for l in D.layouts(template)]
        if names.count(key)==1: wanted=names.index(key)
    candidates=[]
    for i,l in enumerate(D.layouts(template)):
        if wanted is not None and wanted not in (l.name,i):continue
        # Automatic placement assumes horizontal text. Honor explicit vertical layouts.
        if wanted is None and any(x._element.xpath('.//p:ph[@orient="vert"]|.//a:bodyPr[@vert and @vert!="horz"]')
                                  for x in l.placeholders if x.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.TITLE,PH.CENTER_TITLE)):continue
        title=[x for x in l.placeholders if x.placeholder_format.type in (PH.TITLE,PH.CENTER_TITLE)]
        bodies=[x for x in l.placeholders if x.placeholder_format.type in (PH.OBJECT,PH.BODY,PH.SUBTITLE) and x.width and x.height]
        if not title or not bodies:continue
        body=max(bodies,key=lambda x:x.width*x.height)
        # A cover layout carries a subtitle instead of a content body; keep it reachable by name.
        kind=0 if any(x.placeholder_format.type in (PH.OBJECT,PH.BODY) for x in bodies) else 1
        candidates.append((kind if wanted is None else 0,len(bodies),-body.width*body.height,i,D.ph(title[0]),D.ph(body)))
    need(candidates,'no title and content layout; map slots explicitly')
    return min(candidates)[3:]
def default_slots(s):
    title=s.shapes.title
    body=[x for x in s.placeholders if x.has_text_frame and x.text.strip() and x.placeholder_format.type in (PH.BODY,PH.OBJECT)]
    return title,body
def compact(a,kind,log):
    if kind=='revision' and 'input' not in a:
        need('patches' not in a and 'slides' in a,'identify an original deck for revision')
        kind='paper'
    if kind in ('revision','transfer'):
        need('slides' not in a,'do not combine a new deck with existing-deck changes')
        src=D.load(a['input'])
        p=dict(input=a['input'],count=len(src.slides),changes={})
        if kind=='revision':
            p['mode']='edit'
            for row in a['patches']:
                n=row['page']
                need(type(n)==int and 1<=n<=len(src.slides),'patch page out of range')
                need(str(n) not in p['changes'],'combine changes to one page')
                s=src.slides[n-1]
                title,bodies=default_slots(s)
                edits=list(row.get('edits',[]))
                fields=[('title',title),('body',bodies[0] if len(bodies)==1 else None)]
                for name,target in fields:
                    if name not in row:continue
                    need(target is not None,'ambiguous '+name+'; use explicit object id')
                    old,new=row[name]
                    need(target.text==old,'source changed: '+name)
                    edits.append(dict(id=target.shape_id,old=old,**({'paragraphs':new} if isinstance(new,list) else {'new':new,'span':True})))
                need(edits or row.get('notes'),'empty patch')
                p['changes'][str(n)]=dict(edits=edits,source=row.get('source',a['input']+' p'+str(n)),notes=row.get('notes'))
            need(p['changes'],'no changes requested')
            return p
        template=D.load(a['template'])
        l,t,b=choose(template,a.get('layout'))
        p.update(mode='adapt',template=a['template'],layout=l,split_chart=True)
        for i,s in enumerate(src.slides,1):
            title,bodies=default_slots(s)
            need(len(bodies)<=1,'multiple bodies; use detailed slot mapping')
            slots={}
            if title is not None:slots[str(title.shape_id)]=t
            if bodies:slots[str(bodies[0].shape_id)]=b
            p['changes'][str(i)]=dict(slots=slots)
        return p
    l,t,b=choose(D.load(a.get('template')),a.get('layout'))
    pages=[]
    for j,row in enumerate(a['slides'],1):
        role,title,body,loc,note,*rest=row
        need(isinstance(body,list) and body and all(isinstance(z,str) and z.strip() for z in body),'body must be nonempty lines')
        need(note.strip() and loc.strip(),'notes and source required')
        pg=dict(role=role,claim=title,title=title,body=body,source=loc,notes=note,layout=l,title_slot=t,slot=b)
        if rest:
            need(len(rest)==1 and isinstance(rest[0],dict),'one optional object per slide')
            opts=dict(rest[0])
            if 'layout' in opts:
                ll,tt,bb=choose(D.load(a.get('template')),opts.pop('layout'))
                pg.update(layout=ll,title_slot=tt,slot=bb)
            if 'clip' in opts:
                n,rect,caption=opts.pop('clip')
                opts.update(crop=dict(file=a['paper'],page=n,rect=rect),caption=caption)
            need(not(set(opts)-{'crop','caption','image','chart','table','qa','transition','weight','pt','title_pt','min_pt','min_title','visual_slot'}),'unexpected slide option')
            pg.update(opts)
        if kind=='talk':
            pg.setdefault('weight',max(1,D.words(note+' '+pg.get('transition',''))))
        pages.append(pg)
    if a.get('count') is not None:need(type(a['count']) is int and a['count']==len(pages),'slide count mismatch')
    p=dict(mode='new',count=a.get('count',len(pages)),pages=pages,template=a.get('template'))
    if kind=='talk':
        p.update(auto_time=not any(len(row)>5 and 'weight' in row[5] for row in a['slides']),durations=a.get('durations'),rate=a.get('rate',4),audience=a['audience'],goal=a['goal'],seconds=a['seconds'],reserve=a.get('reserve',0))
        need(all(type(p[k])==int for k in ('seconds','reserve')),'whole seconds required')
        p['strict']=a.get('strict',False)
        p['lock_durations']=a.get('lock_durations',False)
        need(type(p['lock_durations']) is bool,'lock_durations must be true or false')
        need(not p['lock_durations'] or p['durations'] is not None,'Provide the fixed page durations')
        for i,z in enumerate(pages[:-1],1):
            if not z.get('transition'):
                need(not p['strict'],'missing spoken transition')
                log['pending'].append(dict(page=i,reason='补充到下一页的口头过渡'))
        if p['reserve'] and not any(z.get('qa') for z in pages):
            need(not p['strict'],'Missing Q&A')
            p['no_qa']=True
            log['pending'].append(dict(reason='已保留问答时间，待补有依据的回答'))
        if not any(z.get('qa') for z in pages) and not p['reserve']:
            p['no_qa']=True
    return p

def audit(plan,file,log):
    new=D.load(file)
    mode=plan['mode']
    need(len(new.slides)==plan['count'],'page count changed')
    if plan.get('footer') is True and mode=='new':
        for r in plan['footers']:
            found={o.shape_id:o.text for o in new.slides[r['page']-1].shapes if o.has_text_frame}
            for key in ('source','folio'):
                sid,val=r[key]
                need(found.get(sid)==val,'footer changed during export')
        log['visible_footers']=[r['page'] for r in plan['footers']]
    src=D.load(plan['input']) if mode!='new' else None
    if src:
        before=workbook(plan['input'])
        need(before==workbook(file),'embedded workbook or object changed')
        log['embedding_hashes']=before
    if plan.get('template'):
        tpl=D.load(plan['template'])
        need((new.slide_width,new.slide_height)==(tpl.slide_width,tpl.slide_height),'canvas mismatch')
    for i,(s,row) in enumerate(zip(new.slides,plan['pages']),1):
        if mode=='new':
            flagged=any(x.get('page')==i for x in plan.get('page_pending',[]))
            got=s.shapes.title.text if s.shapes.title is not None else ''
            if got!=row['title']:
                need(flagged or (row.get('overflow') and got and row['title'].startswith(got)),'title lost')
                log['pending'].append(dict(page=i,reason='标题未完整排入版面，余文见讲者备注',action='精简标题或改用更宽版式后重跑'))
            need(row.get('notes','') in notes(s) and row.get('source','') in notes(s),'notes or source lost')
            if 'crop' in row:
                digests=[hashlib.sha256(x.image.blob).hexdigest() for x in s.shapes if hasattr(x,'image')]
                if row['crop']['crop_sha256'] not in digests:
                    need(flagged,'crop bytes changed')
                    log['pending'].append(dict(page=i,reason='原图裁切未进入该页',action='核对物理页与裁切框后重跑'))
            if row.get('chart'):
                c=row['chart'];ch=[z.chart for z in s.shapes if z.has_chart]
                ok=len(ch)==1 and [list(q.values) for q in ch[0].series]==list(c['series'].values()) and [str(x.label) for x in ch[0].plots[0].categories]==list(map(str,c['labels']))
                if not ok:
                    need(flagged,'chart series or labels lost')
                    log['pending'].append(dict(page=i,reason='原生图表未完整进入该页',action='核对系列、单位与标签后重跑'))
            if row.get('table'):
                if tables(s)!=[[[str(z) for z in rr] for rr in row['table']]]:
                    need(flagged,'table content lost')
                    log['pending'].append(dict(page=i,reason='表格内容未完整进入该页',action='核对行列与单元格后重跑'))
        if mode!='edit':
            target=D.layouts(new)[row['layout']]
            need(s.slide_layout.part==target.part,'layout link mismatch')
            if plan.get('template'):
                origin=D.layouts(tpl)[row['layout']]
                need(origin.name==target.name and origin.slide_master.part.partname==target.slide_master.part.partname,'master mapping changed')
        if src:
            old=src.slides[i-1]
            need(graphs(s)==graphs(old),'native graph values changed')
            if not row.get('notes'):need(notes(s)==notes(old),'unexpected note change')
            if mode=='edit':
                allowed={e['id'] for e in row.get('edits',[])}
                keep=lambda slide:{x.shape_id:signature(x) for x in slide.shapes if x.shape_id not in allowed}
                need(keep(old)==keep(s),'non-target shape changed')
                if not allowed:need(signature(s)==signature(old),'unexpected page edit')
                expected={x.shape_id:x.text for x in old.shapes if x.has_text_frame}
                for e in row.get('edits',[]):
                    if 'image' in e or 'cell' in e:continue
                    idx=e['id']
                    expected[idx]='\n'.join(e['paragraphs']) if 'paragraphs' in e else expected[idx].replace(e['old'],e['new'],1)
                need(expected=={x.shape_id:x.text for x in s.shapes if x.has_text_frame},'unexpected text after editing')
            else:
                content=lambda slide:Counter(x.text for x in slide.shapes if x.has_text_frame and x.text.strip())
                need(content(old)==content(s) and tables(old)==tables(s),'lost slide content')
                images=lambda slide:sorted(x.image.sha1 for x in slide.shapes if hasattr(x,'image'))
                need(images(old)==images(s),'picture changed')
        for x in s.shapes:
            u,v,w,h=D.box(x)
            if x.is_placeholder and x.has_text_frame and not x.text.strip():continue
            if None in (u,v,w,h) or min(u,v)<0 or u+w>new.slide_width+100 or v+h>new.slide_height+100:
                log['review'].append(f'check bounds page {i} object {x.shape_id}')
            elif (x.has_chart or x.has_table or x.has_text_frame or hasattr(x,'image')) and min(w,h)<=0:
                raise ValueError(f'zero size page {i} object {x.shape_id}')
        if mode=='adapt':
            for src_id,slot in row.get('slots',{}).items():
                original=next(x for x in old.shapes if x.shape_id==int(src_id))
                if original.text.strip():need(s.placeholders[slot].text==original.text,'target placeholder lost content')
            _,body=default_slots(s)
            for x in body:
                for g in s.shapes:
                    if g.has_chart:
                        need(x.left+x.width<=g.left or g.left+g.width<=x.left or x.top+x.height<=g.top or g.top+g.height<=x.top,'text overlaps chart')
    log['checks']+=['reopened page count, notes and object extents']
    if src:log['checks'].append('original embedded files and native chart values')
    if mode=='edit':log['checks'].append('canonical XML of non-target objects')
    if mode=='adapt':log['checks'].append('text, tables, pictures, chart-body separation and layout links')
    if 'seconds' in plan:
        need(sum(x['duration'] for x in plan['pages'])+plan['reserve']==plan['seconds'],'time budget mismatch')
        cues=json.loads((file.parent/'cues.json').read_text(encoding='utf8'))
        need(len(cues['pages'])==len(plan['pages']),'Missing speaker cue')
def deliver(a,d,kind,log):
    p=compact(a,kind,log)
    if p['mode']=='adapt':
        log['repairs'].append('Automatic placeholder mapping and native chart split enabled')
    if p['mode']=='new':
        need(type(a.get('footer',False)) is bool,'footer must be true or false')
        p['footer']=a.get('footer',False)
    p['repairs']=log['repairs']
    D.build(p,d)
    log['pending'].extend(p.get('page_pending',[]))
    if 'seconds' in p:
        from timing import cues
        cues(d,p,log)
    audit(p,d/'deck.pptx',log)
    log['plan']=p
    if not (d/'deck.pdf').exists():log['review'].append('PDF unavailable: export and inspect in Office')
    else:
        import pymupdf as pdf
        with pdf.open(d/'deck.pdf') as pdfdoc:
            need(len(pdfdoc)==p['count'],'rendered page count mismatch')
            for i,page in enumerate(pdfdoc,1):
                page.get_pixmap(matrix=pdf.Matrix(1.25,1.25)).save(d/f'page-{i}.png')
                if p['mode']=='new' and ''.join(p['pages'][i-1]['title'].split()) not in ''.join(page.get_text().split()):
                    log['review'].append('check title rendering page '+str(i))
    log['review'].append('Review source meaning, inherited fonts, line endings and media in target editor.')
