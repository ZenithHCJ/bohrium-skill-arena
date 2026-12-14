import {open,pages,put,save,text,tags,attr,must,unesc} from './package.mjs'
import {layout,size} from './deck.mjs'
import {posix} from 'node:path'
function place(xml,tag,pr,coords){
 const [x,y,w,h]=coords
 const a='<'+tag+'><a:off x="'+x+'" y="'+y+'"/><a:ext cx="'+w+'" cy="'+h+'"/></'+tag+'>'
 if(xml.includes('<'+tag+'>'))return xml.replace(new RegExp('<'+tag+'>[\\s\\S]*?</'+tag+'>'),a)
 if(xml.includes('<'+pr+'/>'))return xml.replace('<'+pr+'/>','<'+pr+'>'+a+'</'+pr+'>')
 must(xml.includes('<'+pr+'>'),'缺少形状属性')
 return xml.replace('<'+pr+'>','<'+pr+'>'+a)
}
export function run({input='source.pptx',template='target.pptx',layout:want},output='deck.pptx'){
 must(input!==template,'请选择不同的模板与原稿')
 const d=open(input),t=open(template),l=layout(t,want),[W,H]=size(t)
 const orig=new Map(d),preset='ppt/presentation.xml',types='[Content_Types].xml'
 for(const doc of [d,t]){
  must(tags(text(doc,preset),'p:sldMasterId').length===1&&doc.has('ppt/slideMasters/slideMaster1.xml'),'多母版请用详细模式')
 }
 // Import the target master family. Avoid silently dropping logos or linked resources.
 const family=/^ppt\/(slideLayouts|slideMasters)\//
 const content=text(t,types)
 for(const key of [...d.keys()])if(family.test(key))d.delete(key)
 let dst=text(d,types).replace(/<Override\b[^>]*PartName="\/ppt\/(?:slideLayouts|slideMasters)\/[^"]+"[^>]*\/>/g,'')
 for(const [key,b] of t)if(family.test(key)||key==='ppt/theme/theme1.xml'){
  if(key.endsWith('.rels'))for(const r of tags(b.toString(),'Relationship')){
    must(['slideMaster','slideLayout','theme'].includes(attr(r,'Type').split('/').pop())&&attr(r,'TargetMode')!=='External','模板含外部或图像资源，请用详细模式')
    if(attr(r,'Type').endsWith('/theme'))must(attr(r,'Target').endsWith('/theme1.xml'),'非标准主题引用')
  }
  d.set(key,b)
  if(family.test(key)&&key.endsWith('.xml')){
    const tag=tags(content,'Override').find(z=>attr(z,'PartName')==='/'+key)
    must(tag,'缺少模板部件类型');dst=dst.replace('</Types>',tag+'</Types>')
  }
 }
 put(d,types,dst)
 put(d,preset,text(d,preset).replace(/<p:sldSz\b[^>]*\/>/,tags(text(t,preset),'p:sldSz')[0]))
 function rect(...values){return values.map((v,i)=>Math.round(v*(i%2?H:W)))}

 const placeholders=text(t,l.key).match(/<p:sp(?:\s[^>]*)?>[\s\S]*?<\/p:sp>/g)||[]
 function coords(s){
   const off=tags(s,'a:off')[0],ext=tags(s,'a:ext')[0]
   return off&&ext?[+attr(off,'x'),+attr(off,'y'),+attr(ext,'cx'),+attr(ext,'cy')]:null
 }
 function boxFor(id,fallback){
   const shape=placeholders.find(s=>{const ph=tags(s,'p:ph')[0];return ph&&(attr(ph,'idx')||'0')===id})
   const v=shape&&coords(shape)
   if(v)return v
   return fallback
 }
 const head=boxFor(l.title,rect(.05,.04,.90,.17)),body=boxFor(l.body,rect(.055,.25,.89,.64))
 const [bx,by,bw,bh]=body
 const split=Math.round(bw*.415),gap=Math.round(bw*.045)
 const left=[bx,by,split,bh],right=[bx+split+gap,by,bw-split-gap,bh]
 function valid([x,y,w,h]){return x>=0&&y>=0&&w>0&&h>0&&x+w<=W+100&&y+h<=H+100}
 function clear([x,y,w,h],[a,b,c,d]){return x+w<=a||a+c<=x||y+h<=b||b+d<=y}
 must([head,left,right,body].every(valid)&&clear(head,body)&&clear(left,right),'版式占位符有重叠或越界，请用详细模式指定')
 const mapped=[]
 const runs=s=>s.match(/<a:t(?: [^>]*)?>[^<]*<\/a:t>/g)||[]
 for(const key of pages(d)){
  const dir=posix.dirname(key),relkey=dir+'/_rels/'+posix.basename(key)+'.rels',rel=text(d,relkey)
  const old=tags(rel,'Relationship').find(r=>attr(r,'Type').endsWith('/slideLayout'))
  must(old,'缺少版式关系')
  put(d,relkey,rel.replace(old,old.replace('Target="'+attr(old,'Target')+'"','Target="'+posix.relative(dir,l.key)+'"')))
  let xml=text(d,key)
  must(!/<p:(?:pic|grpSp|cxnSp|oleObj)\b|<a:tbl\b/.test(xml),'图片、组合或表格需使用详细映射')
  const frames=xml.match(/<p:graphicFrame>[\s\S]*?<\/p:graphicFrame>/g)||[]
  must(frames.length<=1&&frames.every(s=>s.includes('/chart"')),'只接受单原生图表')
  let count=0,titleCount=0
  xml=xml.replace(/<p:sp>[\s\S]*?<\/p:sp>/g,s=>{
    const ph=tags(s,'p:ph')[0]
    must(ph,'自由文本框请明确映射')
    const title=['title','ctrTitle'].includes(attr(ph,'type'))
    must(title||['','obj','body'].includes(attr(ph,'type')),'不支持的占位符类型')
    if(title)titleCount++;else count++
    const dest='<p:ph type="'+(title?'title':'body')+'" idx="'+(title?l.title:l.body)+'"/>'
    const box=title?head:(frames.length?left:body)
    const answer=place(s.replace(ph,dest),'a:xfrm','p:spPr',box)
    return answer
  })
  must(count<=1&&titleCount<=1,'多个正文或标题不能合并')
  if(frames.length)xml=xml.replace(frames[0],place(frames[0],'p:xfrm','p:spPr',count?right:body))
  put(d,key,xml);mapped.push({slide:key,layout:l.name,charts:frames.length})
 }
 let preserved={notes:0,charts:0,embeddings:0}
 for(const key of pages(d)){
   const xml=text(d,key)
   must(JSON.stringify(runs(text(orig,key)))===JSON.stringify(runs(xml)),'文字发生变化 '+key)
   const boxes=[...(xml.match(/<p:sp>[\s\S]*?<\/p:sp>|<p:graphicFrame>[\s\S]*?<\/p:graphicFrame>/g)||[])].map(coords)
   must(boxes.every(v=>v&&valid(v))&&boxes.every((v,i)=>boxes.slice(i+1).every(b=>clear(v,b))),'实际形状框越界或相交')
   const relkey=posix.dirname(key)+'/_rels/'+posix.basename(key)+'.rels'
   must(tags(text(d,relkey),'Relationship').some(r=>attr(r,'Type').endsWith('/slideLayout')&&posix.join(posix.dirname(key),attr(r,'Target'))===l.key),'版式关联未更新')
 }
 for(const [key,b] of orig){
   if(!/^ppt\/(notesSlides|charts|embeddings)\//.test(key))continue
   must(d.get(key)?.equals(b),'原稿中的备注、图表或工作簿发生变化')
   if(/^ppt\/notesSlides\/notesSlide\d+\.xml$/.test(key))preserved.notes++
   if(/^ppt\/charts\/chart\d+\.xml$/.test(key))preserved.charts++
   if(/^ppt\/embeddings\//.test(key))preserved.embeddings++
 }
 must(size(d).join()===size(t).join()&&d.get(l.key).equals(t.get(l.key)),'模板或画布不一致')
 const record=save(d,output)
 return {...record,layout:l.name,canvas:[W,H],preserved,allSlideTextEqual:true,layoutLinks:true,boxesInside:true,noOverlap:true,readBack:true}
}
