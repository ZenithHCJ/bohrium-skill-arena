import {must,open,save,pages,text,put,esc,unesc} from './package.mjs'
const paragraph=/<a:p(?: [^>]*)?>[\s\S]*?<\/a:p>/g,part=/<a:t(?: [^>]*)?>([^<]*)<\/a:t>/g
function scan(doc){
 const list=[]
 pages(doc).forEach((key,i)=>{
   for(const p of text(doc,key).matchAll(paragraph)){
     let s='',runs=[]
     for(const t of p[0].matchAll(part)){
       const v=unesc(t[1]),offset=p.index+t.index+t[0].indexOf('>')+1
       runs.push({offset,raw:t[1],v,at:s.length});s+=v
     }
     if(s)list.push({key,page:i+1,s,runs,complex:/<a:(br|fld)(?:\s|\/|>)/.test(p[0])})
   }
 })
 return list
}
// Keep unchanged ends in their original styled runs. Map interior boundaries in code points.
function portion(prev,next,from,to){
 const x=Array.from(prev),y=Array.from(next)
 let l=0,r=0
 while(l<Math.min(x.length,y.length)&&x[l]===y[l])l++
 while(r<Math.min(x.length,y.length)-l&&x.at(-1-r)===y.at(-1-r))r++
 function point(at){
  if(at<=0)return 0
  if(at>=prev.length)return y.length
  let n=Array.from(prev.slice(0,at)).length
  if(n<=l)return n
  if(n>=x.length-r)return y.length-(x.length-n)
  return Math.min(n,y.length-r)
 }
 return y.slice(point(from),point(to)).join('')
}
const stripped=s=>s.replace(/(<a:t(?: [^>]*)?>)[^<]*(<\/a:t>)/g,'$1$2')
export function inspect(file='source.pptx'){return scan(open(file)).map(({page,s})=>[page,s])}
export function run(replacements,input='source.pptx',output='deck.pptx'){
 const doc=open(input),list=scan(doc),changes=new Map()
 must(Array.isArray(replacements)&&replacements.length,'需要 [旧文,新文,可选页码] 数组')
 for(const item of replacements){
  const [old,value,page]=item
  must([2,3].includes(item.length)&&[old,value].every(v=>typeof v==='string'&&v.trim()&&!/[\x00-\x1f]/.test(v))&&old!==value,'请提供不同的非空单段文本')
  const hits=[]
  for(const p of list){
   if(page!==undefined&&page!==p.page)continue
   for(let i=p.s.indexOf(old);i>=0;i=p.s.indexOf(old,i+1))hits.push([p,i])
  }
  must(hits.length===1,'需唯一命中，请核对原文、上下文及页码 '+old)
  const [p,i]=hits[0];must(!p.complex,'段落含字段或手工换行，需单独复核')
  if(!changes.has(p))changes.set(p,[])
  const edits=changes.get(p),end=i+old.length
  must(edits.every(t=>t.end<=i||t.start>=end),'同一字符被重复修改')
  edits.push({start:i,end,value,old})
 }
 const files=new Map(),audit=[],original=new Map(doc)
 for(const [p,edits] of changes){
  if(!files.has(p.key))files.set(p.key,[])
  const after=[],before=p.runs.map(r=>r.v)
  for(const r of p.runs){
   let v=r.v
   for(const t of edits.sort((a,b)=>b.start-a.start)){
    const a=t.start-r.at,b=t.end-r.at
    if(b<=0||a>=r.v.length||!r.v.length)continue
    v=v.slice(0,Math.max(0,a))+portion(t.old,t.value,-a,r.v.length-a)+v.slice(b)
   }
   after.push(v)
   if(v!==r.v)files.get(p.key).push({start:r.offset,end:r.offset+r.raw.length,value:esc(v)})
  }
  audit.push({page:p.page,before,after})
  for(const t of edits)p.s=p.s.slice(0,t.start)+t.value+p.s.slice(t.end)
 }
 for(const [key,edits] of files){
  let xml=text(doc,key)
  for(const t of edits.sort((a,b)=>b.start-a.start))xml=xml.slice(0,t.start)+t.value+xml.slice(t.end)
  put(doc,key,xml)
 }
 const actual=scan(doc)
 must(list.length===actual.length&&list.every((p,i)=>actual[i].s===p.s&&actual[i].page===p.page),'有意外文字变更')
 for(const key of files.keys())must(stripped(text(original,key))===stripped(text(doc,key)),'目标页非文字属性变化')
 const report=save(doc,output),result=open(output),changed=[]
 for(const [k,v] of original)if(!result.get(k).equals(v))changed.push(k)
 must(files.size===changed.length&&changed.every(v=>files.has(v)),'发现非目标对象变化')
 const count=pattern=>[...original.keys()].filter(k=>pattern.test(k)).length
 return {...report,changed,audit,replacements:replacements.length,unchangedParts:original.size-changed.length,
         unchangedNotes:count(/^ppt\/notesSlides\/notesSlide\d+\.xml$/),
         unchangedCharts:count(/^ppt\/charts\/chart\d+\.xml$/),
         unchangedEmbeddings:count(/^ppt\/embeddings\//),stylesUnchanged:true,readBack:true}
}
