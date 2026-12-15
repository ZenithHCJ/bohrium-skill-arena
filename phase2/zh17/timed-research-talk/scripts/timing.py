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
    locked=seconds is not None and (plan.get('strict') or plan.get('lock_durations',True))
    if seconds is not None:
        need(plan['auto_time'],'Choose durations or relative weights')
        need(len(seconds)==len(pages) and all(type(x)==int and x>0 for x in seconds),'One positive duration per slide')
        if sum(seconds)!=total and locked and not plan.get('strict') and not plan.get('explicit_lock'):
            delta=sum(seconds)-total
            plan['requested_seconds']=plan['seconds']
            plan['seconds']=sum(seconds)+reserve
            plan.setdefault('pending',[]).append(dict(reason=f'固定分时与可讲预算相差 {delta:+d} 秒，草稿保留原分时和问答。请调整总时长或明确允许重分配。',delta_seconds=delta))
        if sum(seconds)!=total and not plan.get('requested_seconds'):
            need(not locked,'fixed durations do not match budget after Q&A')
            # Distribute remaining seconds by fractional remainder, with a one-second minimum.
            n=len(seconds);denom=sum(seconds)
            allocated=[divmod((total-n)*v,denom) for v in seconds]
            fixed=[1+q for q,_ in allocated]
            for i in sorted(range(n),key=lambda i:-allocated[i][1])[:total-sum(fixed)]:fixed[i]+=1
            plan.setdefault('repairs',[]).append(['rebalance durations',seconds,fixed])
            plan['durations']=seconds=fixed
            plan.setdefault('review',[]).append('durations rebalanced to fit the budget after Q&A; set lock_durations:true to keep them fixed')
    else:
        cursor=0;seconds=[]
        for i in range(len(weights)):
            stop=i+1+round((total-len(weights))*sum(weights[:i+1])/sum(weights))
            seconds.append(stop-cursor);cursor=stop
    # Move only spare seconds, preserving as much of the requested timeline as possible.
    minimum=[max(1,math.ceil(estimate(spoken(x),rate))) for x in pages]
    plan['minimum_seconds']=minimum
    if not locked and not (plan.get('strict') and not plan['auto_time']) and any(t<m for t,m in zip(seconds,minimum)):
        if sum(minimum)<=total:
            fixed=[max(t,m) for t,m in zip(seconds,minimum)]
            gap=sum(fixed)-total
            for j in sorted(range(len(fixed)),key=lambda j:minimum[j]-fixed[j]):
                delta=min(gap,fixed[j]-minimum[j])
                fixed[j]-=delta;gap-=delta
                if not gap:break
        else:
            # No feasible timeline. Spread the deficit by speaking load, never steal Q&A.
            extra=total-len(pages)
            share=[divmod(extra*w,sum(minimum)) for w in minimum]
            fixed=[1+n for n,_ in share]
            for j in sorted(range(len(fixed)),key=lambda j:-share[j][1])[:total-sum(fixed)]:fixed[j]+=1
        if fixed!=seconds:
            plan.setdefault('repairs',[]).append(['speech and transition time',seconds,fixed])
            seconds=fixed
            if plan.get('durations') is not None:plan['durations']=fixed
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
        if c['rehearse']:
            msg=f"第 {c['page']} 页估计超时 {sec-duration:.2f} 秒，保留原稿，请精简或将次要信息移至备讲。"
            c['action']=msg
            log['review'].append(msg)
            log['pending'].append(dict(page=c['page'],reason=msg))
        elif c['underfilled']:log['review'].append('Rehearse slide '+str(c['page'])+' using the supplied script')
        t=lambda x:f'{x//60:02d}:{x%60:02d}'
        rows.extend([f"{t(elapsed)}–{t(elapsed+duration)}    {c['claim']}",orig['notes']])
        if orig.get('transition') and orig['transition'] not in orig['notes']:rows.append(orig['transition'])
        rows.extend([orig['source'],'']);elapsed+=duration
    need(len(data['pages'])==len(plan['pages']) and elapsed+plan['reserve']==plan['seconds'],'Q&A reservation lost')
    questions=[{'qa':p['qa'],'source':p['source']} for p in plan['pages'] if p.get('qa')]
    if plan['reserve']:rows.append(f"{t(elapsed)}–{t(plan['seconds'])}    Q&A")
    for q in questions:q['estimated_seconds']=round(estimate(q['qa'],rate),2)
    cost=round(sum(q['estimated_seconds'] for q in questions),2)
    data.update(qa_estimated_seconds=cost,qa_reserve_seconds=plan['reserve'],qa_overrun_seconds=round(max(0,cost-plan['reserve']),2))
    if cost>plan['reserve']:
        msg=f"问答备选合读约 {cost:g} 秒，预留 {plan['reserve']} 秒。请按现场问题选用。"
        log['review'].append(msg);rows.append(msg)
    rows.extend(q['qa']+'  /  '+q['source'] for q in questions)
    data.update(estimated_minimum_seconds=sum(plan['minimum_seconds']),
                fits_estimate=not any(r['rehearse'] for r in data['pages']),
                unscheduled_seconds=sum(max(0,m-c['seconds']) for m,c in zip(plan['minimum_seconds'],data['pages'])))
    if 'requested_seconds' in plan:
        data.update(requested_seconds=plan['requested_seconds'],budget_delta_seconds=plan['seconds']-plan['requested_seconds'],fits_budget=False)
        rows.insert(0,f"草稿 · 目标 {plan['requested_seconds']} 秒，实际排程 {plan['seconds']} 秒（含问答）")
    data.update(total_seconds=plan['seconds'],speech_seconds=elapsed,questions=questions,rate=rate)
    f.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    (d/'speaker.txt').write_text('\n'.join([plan['audience'],plan['goal'],'',*rows])+'\n',encoding='utf8')

