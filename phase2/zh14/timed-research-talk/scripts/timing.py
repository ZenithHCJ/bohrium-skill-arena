"""Adapt using supplied audience alternatives. Allocate spoken time independently of Q&A."""
import re,math,json
def need(test,msg):
    if not test:raise ValueError(msg)
def estimate(text,rate):
    han=len(re.findall(r'[\u3400-\u9fff]',text))
    other=len(re.findall(r"[^\W_\u3400-\u9fff]+(?:[-.'][^\W_\u3400-\u9fff]+)*",text))
    return han/rate+other/2
def spoken(row):
    note=row['notes'];bridge=row.get('transition') or ''
    return note+(' '+bridge if bridge and bridge not in note else '')
def budget(plan):
    pages=plan['pages'];reserve=plan['reserve'];total=plan['seconds']-reserve
    need(total>=len(pages) and reserve>=0,'Speech must leave at least one second per slide')
    need(str(plan['audience']).strip() and str(plan['goal']).strip(),'Supply audience and goal')
    rate=plan.get('rate',4.0)
    need(type(rate) in (int,float) and math.isfinite(rate) and rate>0,'rate is Chinese characters per second')
    weights=[max(1.0,estimate(spoken(x),rate)) if plan['auto_time'] else x['weight'] for x in pages]
    need(all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in weights),'Invalid slide weight')
    seconds=plan.get('durations')
    if seconds is not None:
        need(plan['auto_time'],'Choose durations or relative weights')
        need(len(seconds)==len(pages) and all(type(x)==int and x>0 for x in seconds) and sum(seconds)==total,'durations must sum to seconds minus reserve')
    else:
        cursor=0;seconds=[]
        for i in range(len(weights)):
            stop=i+1+round((total-len(weights))*sum(weights[:i+1])/sum(weights))
            seconds.append(stop-cursor);cursor=stop
    cursor=0
    for a,d in zip(pages,seconds):
        a.update(start=cursor,duration=d)
        cursor+=d
    need(cursor+reserve==plan['seconds'],'Timing mismatch')
def profile(a):
    audience=a['audience']
    for s in a['slides']:
        if not isinstance(s,dict) or 'variants' not in s:continue
        choices=s.pop('variants')
        pick=choices.get(audience,choices.get('default'))
        need(isinstance(pick,dict) and pick and not set(pick)-{'body','notes','transition','qa'},'No matching audience variant or unsupported field')
        s.update(pick)
def cues(d,plan,log):
    f=d/'cues.json'
    data=json.loads(f.read_text(encoding='utf8'))
    elapsed=0;rows=[]
    rate=plan.get('rate',4)
    for orig,c in zip(plan['pages'],data['pages']):
        duration=c['seconds']
        need(orig['start']==elapsed and orig['duration']==duration,'Timeline drift')
        sec=estimate(spoken(orig),rate)
        c.update(estimated_speech_seconds=round(sec,2),rehearse=sec>duration,underfilled=sec<.65*duration,
                 missing_seconds=round(max(0,duration-sec),2),overrun_seconds=round(max(0,sec-duration),2),
                 start_seconds=elapsed,end_seconds=elapsed+duration,script=orig['notes'])
        if c['rehearse'] or c['underfilled']:log['review'].append('Rehearse slide '+str(c['page'])+' using the supplied script')
        t=lambda x:f'{x//60:02d}:{x%60:02d}'
        rows.extend([f"{t(elapsed)}–{t(elapsed+duration)}    {c['claim']}",orig['notes']])
        if orig.get('transition') and orig['transition'] not in orig['notes']:rows.append(orig['transition'])
        rows.extend([orig['source'],'']);elapsed+=duration
    need(len(data['pages'])==len(plan['pages']) and elapsed+plan['reserve']==plan['seconds'],'Q&A reservation lost')
    questions=[{'qa':p['qa'],'source':p['source']} for p in plan['pages'] if p.get('qa')]
    if plan['reserve']:rows.append(f"{t(elapsed)}–{t(plan['seconds'])}    Q&A")
    rows.extend(q['qa']+'  /  '+q['source'] for q in questions)
    data.update(total_seconds=plan['seconds'],speech_seconds=elapsed,questions=questions,rate=rate)
    f.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    (d/'speaker.txt').write_text('\n'.join([plan['audience'],plan['goal'],'',*rows])+'\n',encoding='utf8')

