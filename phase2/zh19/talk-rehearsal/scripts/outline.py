"""New slides from short, source-anchored speaker outlines."""
from office import *
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE,XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
def parse(j):
    pages=[];r=None;audience=getattr(j.a,'audience','')
    for no,raw in enumerate(read(j.file).splitlines(),1):
        s=raw.strip()
        if not s:continue
        if s.startswith('# '):
            r=dict(title=s[2:].strip(),line=no,body=[],notes=[],bonus=[],choices={},source='',table=[],qa=[],transition='',media=None)
            pages.append(r);continue
        if not r:raise ValueError('Start a slide with # and a space')
        key=s[0];v=s[1:].strip()
        if key=='-':r['body'].append(v)
        elif key=='>':
            m=re.match(r'^\[([^\]]+)\]\s*(.*)',v)
            if m:r['choices'].setdefault(m[1],[]).append(m[2])
            else:r['notes'].append(v)
        elif key=='@':
            if r['source']:j.flag(no,'Use one primary source. Add secondary citations to notes.')
            else:r['source']=v
        elif key in ('!','='):
            if r['media'] or r['table']:j.flag(no,'One main visual per page. Keep secondary evidence in notes.');continue
            r['media']=(key,v)
        elif key=='|':
            if r['media']:j.flag(no,'Already has a visual');continue
            r['table'].append([c.strip() for c in s.strip('|').split('|')])
        elif key=='~':r['transition']=v
        elif key=='+':r['bonus'].append(v)
        elif key=='?':r['qa'].append(v)
        else:r['body'].append(s)
    need(pages,'Empty outline')
    for i,r in enumerate(pages,1):
        if r['choices'] and audience:
            if audience in r['choices']:r['notes']=r['choices'][audience]
            else:j.flag(i,'No matching audience version. Recheck the base text.')
        if not r['notes']:j.flag(i,'Speaker notes missing')
        if not r['source']:j.flag(i,'Add a source line with @')
        if not r['body'] and not r['table'] and not r['media']:j.flag(i,'Empty slide body')
    return pages
def timing(j,pages):
    a=j.a
    need(math.isfinite(a.rate) and a.rate>0 and 0<=a.reserve<a.seconds,'Check duration, reserve and speaking rate')
    def cost(s):
        raw=re.sub(r'[A-Za-z]+(?:[-/][a-zA-Z]+)*','中中',s)
        return max(1,math.ceil(len(re.sub(r'[\s，。！？、,.!?；]','',raw))/a.rate))
    def sent(r):return ''.join(r['notes']+[r['transition']])
    avail=a.seconds-a.reserve
    need(avail>=len(pages),'Speech budget shorter than the page count')
    used=sum(cost(sent(r)) for r in pages)
    for i,r in enumerate(pages,1):
        if i<len(pages) and not r['transition']:j.r['review'].append('Check oral transition from page '+str(i))
        for option in r['bonus']:
            prior=cost(sent(r));r['notes'].append(option)
            new=used+cost(sent(r))-prior
            if new<=avail:used=new
            else:
                r['notes'].pop();j.r['changes'].append(dict(page=i,omitted_optional=option))
    if used>avail:j.flag('duration',f'Core script needs about {used-avail}s beyond the budget. Keep the claims and shorten manually.')
    if used<avail*.7:j.r['review'].append('Plan additional demonstrations or evidence. Speech may finish early.')
    qs=[dict(page=i,qa=q,source=r['source'],estimate=cost(q)) for i,r in enumerate(pages,1) for q in r['qa']]
    if a.reserve and not qs:j.flag('questions','Reserved time has no sourced Q&A')
    if qs and sum(q['estimate'] for q in qs)>a.reserve:j.r['review'].append('Use selected Q&A only. The list exceeds the reserve.')
    raw=[cost(sent(r)) for r in pages]
    # Give each slide at least one second. Allocate the rest by largest remainder.
    w=[(x-1) for x in raw] if used>len(pages) else list(raw)
    ideal=[(avail-len(pages))*x/sum(w) for x in w]
    seconds=[1+int(x) for x in ideal]
    for i in sorted(range(len(raw)),key=lambda i:-(ideal[i]%1))[:avail-sum(seconds)]:seconds[i]+=1
    cur=0;items=[]
    for i,(r,t) in enumerate(zip(pages,seconds),1):
        items.append(dict(page=i,start_seconds=cur,seconds=t,estimate=raw[i-1],script=sent(r),source=r['source'],transition=r['transition']))
        cur+=t
    need(cur==avail,'Allocation error')
    save(j.out/'cues.json',dict(audience=a.audience,seconds=a.seconds,reserve=a.reserve,pages=items,questions=qs,estimate=used,rate=a.rate))
    j.r['timing']=dict(speech_seconds=avail,reserve=a.reserve,estimated_seconds=used)
    j.r['review'].append('Estimate only. Rehearse with the actual speaker.')
def proof(j,doc,r,i):
    if doc is None:return None
    pos,sep,quote=r['source'].partition('|')
    try:
        page=int(pos)
        need(1<=page<=len(doc),'Page outside PDF')
        obj=doc[page-1]
        full=obj.get_text()
        simple=lambda x:re.sub(r'\s+','',unicodedata.normalize('NFKC',x)).casefold()
        if not sep or not quote.strip() or simple(quote) not in simple(full):
            j.flag(i,'Recheck primary quotation and page against the PDF. Do not reuse an unverified crop.')
            return None
        r['cite']=f'{j.a.paper.name}  ·  p. {page}'
        r['raw_page']=full
        return obj
    except (IndexError,ValueError):j.flag(i,'Expected @ physical page | literal quote');return None

def draw_visual(j,s,r,page,frame,num):
    x,y,w,h=frame
    if r['table']:
        rows=r['table'];need(all(len(t)==len(rows[0]) for t in rows),'Check table columns')
        table=s.shapes.add_table(len(rows),len(rows[0]),*map(Pt,(x,y+(h-min(h,len(rows)*42))/2,w,min(h,len(rows)*42)))).table
        for a,row in enumerate(rows):
            for b,val in enumerate(row):
                c=table.cell(a,b);c.text=val
                for p in c.text_frame.paragraphs:p.font.size=Pt(14)
                if len(val)*12>w/len(row):j.r['review'].append(f'Check page {num} table cell {a+1},{b+1}')
        return
    typ,details=r['media']
    if typ=='!':
        if details.startswith('crop '):
            need(page is not None,'Crop requires a verified physical page')
            area=pdf.Rect(*[float(x) for x in details[5:].split(',')])
            need(page.rect.contains(area) and not area.is_empty,'Crop outside page')
            content=page.get_pixmap(clip=area,dpi=200).tobytes('png')
            j.record(num,crop_pt=list(area),page=page.number+1,sha256=hashlib.sha256(content).hexdigest())
        else:
            f=(j.file.parent/details).resolve()
            need(f.suffix.lower() in ('.jpg','.jpeg','.png'),'Use PNG/JPEG or a PDF crop')
            j.register(f);content=f.read_bytes()
        with Image.open(BytesIO(content)) as im:ow,oh=im.size
        z=min(w/ow,h/oh);ww,hh=ow*z,oh*z
        s.shapes.add_picture(BytesIO(content),*map(Pt,(x+(w-ww)/2,y+(h-hh)/2,ww,hh)))
    else:
        unit,*pairs=[v.strip() for v in details.split('|')]
        need(unit and pairs,'Use = metric (unit) | category=number')
        labels=[];vals=[];places=0
        for pair in pairs:
            label,sep,val=pair.rpartition('=')
            need(sep and label and label not in labels and math.isfinite(float(val)),'Supply unique categories and actual numeric values')
            labels.append(label);vals.append(float(val))
            if '.' in val:places=max(places,len(val.split('.')[-1]))
            if 'raw_page' in r and not re.search(r'(?<![0-9.])'+re.escape(val)+r'(?![0-9.])',r['raw_page']):j.flag(num,'Verify value '+val+' against the primary page')
        data=CategoryChartData();data.categories=labels;data.add_series(unit,vals)
        chart=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,*map(Pt,(x,y,w,h)),data).chart
        chart.has_title=True;chart.chart_title.text_frame.text=unit
        chart.chart_title.text_frame.paragraphs[0].font.size=Pt(15)
        chart.has_legend=False;plot=chart.plots[0];plot.has_data_labels=True
        plot.data_labels.number_format='0'+('.'+'0'*places if places else '')
        plot.data_labels.font.size=Pt(14);plot.data_labels.position=XL_LABEL_POSITION.OUTSIDE_END
        chart.series[0].format.fill.solid();chart.series[0].format.fill.fore_color.rgb=RGBColor.from_string(CYAN)
        if min(vals)>=0:chart.value_axis.minimum_scale=0
        if max(vals)<=0 and min(vals)<0:chart.value_axis.maximum_scale=0
        j.record(num,native_chart=unit,labels=labels,values=vals)
        j.r['review'].append(f'Page {num}. Confirm row and column associations, rounding and units by eye.')
def create(j,kind):
    a=j.a;pages=parse(j)
    doc=None
    if a.template:j.register(a.template)
    if a.paper:j.register(a.paper);doc=pdf.open(a.paper)
    if kind==8:timing(j,pages)
    p=Presentation(str(a.template)) if a.template else Presentation()
    if a.template:clean(p)
    else:p.slide_width=12192000;p.slide_height=6858000
    W,H=dims(p)
    for i,r in enumerate(pages,1):
        ref=proof(j,doc,r,i);head=r['title']
        j.record(i,outline_line=r['line'],title=head,reference=r['source'])
        layout=pick(p,a.layout);s=p.slides.add_slide(layout)
        title=s.shapes.title
        candidates=[o for o in s.placeholders if o is not title and o.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.SUBTITLE)]
        body=candidates[0] if candidates else None
        x=.062*W;cw=W-2*x
        if title is None:title=native_text(s,x,.055*H,cw,.17*H)
        place(title,(x,.052*H,cw,.165*H));box(title,head,textsize(j,head,cw,.165*H,30,17,i),NAVY,True)
        bar=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Pt(x),Pt(.223*H),Pt(min(90,cw*.2)),Pt(3))
        bar.fill.solid();bar.fill.fore_color.rgb=RGBColor.from_string(CYAN);bar.line.fill.background()
        visual=bool(r['table'] or r['media']);items=r['body']
        bw=cw*.395 if visual else cw
        if body is None:body=native_text(s,x,.26*H,bw,.57*H)
        if items:
            step=H*.57/len(items);start=.267*H
            for ix,t in enumerate(items):
                obj=body if ix==0 else native_text(s,x,start+ix*step,bw,step-4)
                place(obj,(x,start+ix*step,bw,step-4))
                big=ix==0 and not visual
                font=textsize(j,t,bw,step-5,27 if big else (19 if visual else 21),13,i)
                box(obj,t,font,CYAN if ix==0 else NAVY,big)
        else:body._element.getparent().remove(body._element)
        if visual:
            pad=cw*.445 if items else 0
            try:draw_visual(j,s,r,ref,(x+pad,.256*H,cw-pad,.588*H),i)
            except (ValueError,TypeError,OSError,IndexError) as ex:j.flag(i,ex)
        src=r.get('cite',r['source'])
        fs=textsize(j,src,cw-68,H*.09,11,9,i)
        box(native_text(s,x,H*.874,cw-68,H*.09),src,fs,SLATE)
        box(native_text(s,W-x-60,H*.88,60,H*.08),f'{i} / {len(pages)}',12,CYAN,True,PP_ALIGN.RIGHT)
        words=''.join(r['notes']+[r['transition']])
        s.notes_slide.notes_text_frame.text='\n'.join(x for x in [words,r['source'],*r['qa']] if x)
    if doc:doc.close()
    f=j.out/('draft.pptx' if j.r['uncertainty'] else 'deck.pptx')
    p.save(str(f));again=Presentation(str(f))
    for i,(a1,a2) in enumerate(zip(p.slides,again.slides),1):
        need(signature(a1)==signature(a2),'Content changed on page '+str(i))
    if not j.a.paper and kind==6:j.r['review'].append('No original PDF supplied. Verify all citations.')
    finish(j,f,size(p),len(pages))
def main(kind):
    p=pgparser('Academic talk from an editable outline')
    p.add_argument('--paper',type=Path)
    if kind==8:
        p.add_argument('--audience',required=True);p.add_argument('--seconds',required=True,type=int)
        p.add_argument('--reserve',default=0,type=int);p.add_argument('--rate',type=float,default=4)
    run(p,lambda j:create(j,kind))
