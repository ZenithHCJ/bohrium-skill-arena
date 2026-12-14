import {create} from './deck.mjs'
import {must} from './package.mjs'
import fs from 'node:fs'
function seconds(t){
 if(typeof t==='string'&&/^\d+:[0-5]\d$/.test(t)){let [m,s]=t.split(':').map(Number);t=60*m+s}
 must(Number.isInteger(t)&&t>=0,'请用非负整数秒或 m:ss')
 return t
}
export function run(a){
 const total=seconds(a.seconds),reserve=seconds(a.reserve||0),free=total-reserve,n=a.slides.length
 must(free>=n&&n>0&&(!reserve||a.slides.at(-1).qa?.trim()),'时间不足或末页缺少问答')
 const estimates=a.slides.map((s,i)=>{
  must(s.notes?.trim()&&(i===n-1||s.transition?.trim()),'缺讲稿或过渡')
  const t=s.notes+' '+(s.transition||'')
  return (t.match(/[\u3400-\u9fff]/gu)||[]).length/4+(t.match(/[A-Za-z0-9]+/g)||[]).length/2
 })
 const weights=a.slides.map((s,i)=>s.weight??Math.max(1,estimates[i]))
 must(weights.every(x=>Number.isFinite(x)&&x>0),'权重必须是正数')
 let cursor=0,used=0;const sum=weights.reduce((a,b)=>a+b,0)
 const pages=a.slides.map((s,i)=>{
   used+=weights[i]
   const start=cursor;cursor=i+1+Math.round((free-n)*used/sum)
   const duration=cursor-start,est=estimates[i]
   return {page:i+1,start:Math.floor(start/60)+':'+String(start%60).padStart(2,'0'),seconds:duration,estimated_speech_seconds:est,underfilled:est<duration*.75,rehearse:est>duration,source:s.source,claim:s.title,transition:s.transition||'',qa:s.qa||''}
 })
 must(cursor===free&&!fs.existsSync('cues.json'),'检查预算或换空目录')
 const result=create({...a,slides:a.slides.map((s,i)=>({...s,seconds:pages[i].seconds}))})
 fs.writeFileSync('cues.json',JSON.stringify({total,reserve,pages},null,2),{flag:'wx'})
 must(JSON.parse(fs.readFileSync('cues.json','utf8')).pages.reduce((t,r)=>t+r.seconds,reserve)===total,'时长核对失败')
 return {...result,total,reserve,cues:'cues.json',review:pages.filter(s=>s.underfilled||s.rehearse).map(s=>[s.page,s.estimated_speech_seconds,s.seconds])}
}
