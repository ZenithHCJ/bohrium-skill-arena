import fs from 'node:fs'
import {open,save,must,esc,attr,tags,put,text} from './package.mjs'
const D='http://schemas.openxmlformats.org/',P=D+'presentationml/2006/main',R=D+'officeDocument/2006/relationships',A=D+'drawingml/2006/main'
const ns=' xmlns:p="'+P+'" xmlns:a="'+A+'" xmlns:r="'+R+'"',header='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
const tree='<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
const clr='<p:clrMap accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" folHlink="folHlink" hlink="hlink" tx1="dk1" tx2="dk2"/>'
const rel=(id,type,target)=>'<Relationship Id="'+id+'" Type="'+R+'/'+type+'" Target="'+target+'"/>'
const rels=(...rows)=>header+'<Relationships xmlns="'+D+'package/2006/relationships">'+rows.join('')+'</Relationships>'
const override=(key,type)=>'<Override PartName="/'+key+'" ContentType="application/vnd.openxmlformats-officedocument.presentationml.'+type+'+xml"/>'
export function layout(doc,want){
 const list=[]
 for(const [key,b] of doc)if(/^ppt\/slideLayouts\/slideLayout\d+\.xml$/.test(key)){
   const xml=b.toString(),name=attr(tags(xml,'p:cSld')[0]||'','name'),ph=tags(xml,'p:ph')
   const title=ph.find(x=>['title','ctrTitle'].includes(attr(x,'type'))),body=ph.find(x=>['body','obj',''].includes(attr(x,'type')))
   if(title&&body&&(!want||want.trim()===name))list.push({key,name,title:attr(title,'idx')||'0',body:attr(body,'idx')||'1',rank:attr(tags(xml,'p:sldLayout')[0],'type')==='obj'?0:1})
 }
 must(list.length,'模板中没有对应的标题和正文版式')
 return list.sort((a,b)=>a.rank-b.rank||a.key.localeCompare(b.key))[0]
}
export function size(doc){
 const el=tags(text(doc,'ppt/presentation.xml'),'p:sldSz')[0],w=Number(attr(el,'cx')),h=Number(attr(el,'cy'))
 must(w>0&&h>0,'画布尺寸缺失');return [w,h]
}
function plain(){
 const doc=new Map()
 put(doc,'_rels/.rels',rels(rel('rId1','officeDocument','ppt/presentation.xml')))
 put(doc,'ppt/presentation.xml',header+'<p:presentation'+ns+'><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst/><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
 put(doc,'ppt/_rels/presentation.xml.rels',rels(rel('rId1','slideMaster','slideMasters/slideMaster1.xml')))
 put(doc,'ppt/slideMasters/slideMaster1.xml',header+'<p:sldMaster'+ns+'><p:cSld>'+tree+'</p:spTree></p:cSld>'+clr+'<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
 put(doc,'ppt/slideMasters/_rels/slideMaster1.xml.rels',rels(rel('rId1','slideLayout','../slideLayouts/slideLayout1.xml'),rel('rId2','theme','../theme/theme1.xml')))
 const ph=(n,type)=>'<p:sp><p:nvSpPr><p:cNvPr id="'+(n+2)+'" name="'+type+'"/><p:cNvSpPr/><p:nvPr><p:ph idx="'+n+'" type="'+type+'"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
 put(doc,'ppt/slideLayouts/slideLayout1.xml',header+'<p:sldLayout'+ns+' type="obj"><p:cSld name="标题和内容">'+tree+ph(0,'title')+ph(1,'body')+'</p:spTree></p:cSld></p:sldLayout>')
 put(doc,'ppt/slideLayouts/_rels/slideLayout1.xml.rels',rels(rel('rId1','slideMaster','../slideMasters/slideMaster1.xml')))
 const palette=['dk1','lt1','dk2','lt2','accent1','accent2','accent3','accent4','accent5','accent6','hlink','folHlink'].map((k,i)=>'<a:'+k+'><a:srgbClr val="'+['11263A','FFFFFF','184663','EEF5F7','00756A','285CA4','AC451D','57428B','427D46','B76631','15598F','71386A'][i]+'"/></a:'+k+'>').join('')
 const font='<a:latin typeface="Calibri"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/>',fill='<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
 put(doc,'ppt/theme/theme1.xml',header+'<a:theme xmlns:a="'+A+'" name="Paper"><a:themeElements><a:clrScheme name="Paper">'+palette+'</a:clrScheme><a:fontScheme name="Paper"><a:majorFont>'+font+'</a:majorFont><a:minorFont>'+font+'</a:minorFont></a:fontScheme><a:fmtScheme name="Paper"><a:fillStyleLst>'+fill.repeat(3)+'</a:fillStyleLst><a:lnStyleLst>'+('<a:ln w="12700">'+fill+'</a:ln>').repeat(3)+'</a:lnStyleLst><a:effectStyleLst>'+'<a:effectStyle><a:effectLst/></a:effectStyle>'.repeat(3)+'</a:effectStyleLst><a:bgFillStyleLst>'+fill.repeat(3)+'</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')
 put(doc,'[Content_Types].xml',header+'<Types xmlns="'+D+'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+override('ppt/presentation.xml','presentation.main')+override('ppt/slideMasters/slideMaster1.xml','slideMaster')+override('ppt/slideLayouts/slideLayout1.xml','slideLayout')+'<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/></Types>')
 return doc
}
function notesShape(v){
 return '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:cNvSpPr/><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>'+v.split(/\r?\n/).map(t=>'<a:p><a:r><a:rPr lang="zh-CN"/><a:t>'+esc(t)+'</a:t></a:r></a:p>').join('')+'</p:txBody></p:sp>'
}
const width=s=>Array.from(s).reduce((n,c)=>n+(c.charCodeAt(0)<128?.55:1),0)
function shape(id,ph,lines,rect,W,H,title){
 const [x,y,w,h]=rect.map((n,j)=>Math.round(n*(j%2?H:W)))
 let pt=title?31:23
 const fits=()=>lines.reduce((n,l)=>n+Math.ceil(width(l)*pt/Math.max(1,w/12700-24))*pt*1.42+10,0)<h/12700
 while(!fits()&&pt>17)pt--
 must(fits(),'要点过多，请拆页或缩短正文')
 const body=lines.map(t=>'<a:p><a:pPr><a:spcAft><a:spcPts val="950"/></a:spcAft><a:buNone/></a:pPr><a:r><a:rPr lang="zh-CN" sz="'+(pt*100)+'" b="'+(title?1:0)+'"><a:solidFill><a:srgbClr val="'+(title?'143E5C':'253D50')+'"/></a:solidFill><a:ea typeface="Microsoft YaHei"/></a:rPr><a:t>'+esc(t)+'</a:t></a:r></a:p>').join('')
 return '<p:sp><p:nvSpPr><p:cNvPr id="'+id+'" name="'+(title?'Title':'Body')+'"/><p:cNvSpPr/><p:nvPr><p:ph type="'+(title?'title':'body')+'" idx="'+ph+'"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="'+x+'" y="'+y+'"/><a:ext cx="'+w+'" cy="'+h+'"/></a:xfrm></p:spPr><p:txBody><a:bodyPr anchor="ctr"/><a:lstStyle/>'+body+'</p:txBody></p:sp>'
}
export function create(a,output='deck.pptx'){
 const doc=a.template?open(a.template):plain(),l=layout(doc,a.layout),[w,h]=size(doc)
 const pres='ppt/presentation.xml',pr='ppt/_rels/presentation.xml.rels',ct='[Content_Types].xml'
 let xml=text(doc,pres),r=text(doc,pr),types=text(doc,ct),ids=''
 must(a.slides?.length>0&&a.slides.length<=80,'缺少页面或页数过多')
 must(!/<p:(?:custShowLst|sectionLst)|<p14:sectionLst/.test(xml),'模板含节或自定义放映，请用 Python')
 for(const q of [...doc.keys()])if(/^ppt\/(slides|notesSlides)\//.test(q))doc.delete(q)
 types=types.replace(/<Override\b[^>]*PartName="\/ppt\/(?:slides|notesSlides)\/[^"]+"[^>]*\/>/g,'')
 r=r.replace(/<Relationship\b[^>]*Type="[^"]+\/slide"[^>]*\/>/g,'')
 if(!doc.has('ppt/notesMasters/notesMaster1.xml')){
   must(!/<p:notesMasterIdLst/.test(xml)&&doc.has('ppt/theme/theme1.xml'),'不支持此备注母版')
   put(doc,'ppt/notesMasters/notesMaster1.xml',header+'<p:notesMaster'+ns+'><p:cSld>'+tree+notesShape('')+'</p:spTree></p:cSld>'+clr+'</p:notesMaster>')
   put(doc,'ppt/notesMasters/_rels/notesMaster1.xml.rels',rels(rel('rId1','theme','../theme/theme1.xml')))
   xml=xml.replace('</p:sldMasterIdLst>','</p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="paperNotes"/></p:notesMasterIdLst>')
   r=r.replace('</Relationships>',rel('paperNotes','notesMaster','notesMasters/notesMaster1.xml')+'</Relationships>')
   types=types.replace('</Types>',override('ppt/notesMasters/notesMaster1.xml','notesMaster')+'</Types>')
 }
 a.slides.forEach((s,i)=>{
   must(typeof s.title==='string'&&Array.isArray(s.body)&&s.body.length&&[s.title,s.notes,s.source,...s.body].every(x=>typeof x==='string'&&x.trim()&&!/[\x00-\x08\x0b-\x1f]/.test(x)),'缺少标题、正文、讲稿或出处')
   must(!['image','chart','table','clip','crop'].some(k=>k in s),'含图表的页面请改用 Python')
   const n=i+1,key='ppt/slides/slide'+n+'.xml',note='ppt/notesSlides/notesSlide'+n+'.xml',rid='paperSlide'+n
   must(!r.includes('"'+rid+'"'),'关系编号冲突')
   ids+='<p:sldId id="'+(255+n)+'" r:id="'+rid+'"/>'
   r=r.replace('</Relationships>',rel(rid,'slide',key.slice(4))+'</Relationships>')
   types=types.replace('</Types>',override(key,'slide')+override(note,'notesSlide')+'</Types>')
   const title=shape(2,l.title,[s.title],[.055,.05,.89,.20],w,h,true),body=shape(3,l.body,s.body,[.06,.27,.88,.60],w,h,false)
   put(doc,key,header+'<p:sld'+ns+'><p:cSld>'+tree+title+body+'</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')
   put(doc,'ppt/slides/_rels/slide'+n+'.xml.rels',rels(rel('rId1','slideLayout','../'+l.key.slice(4)),rel('rId2','notesSlide','../notesSlides/notesSlide'+n+'.xml')))
   const speech=[s.notes,s.transition,s.qa,s.seconds?String(s.seconds)+' s':'',s.source].filter(Boolean).join('\n')
   put(doc,note,header+'<p:notes'+ns+'><p:cSld>'+tree+notesShape(speech)+'</p:spTree></p:cSld></p:notes>')
   put(doc,'ppt/notesSlides/_rels/notesSlide'+n+'.xml.rels',rels(rel('rId1','notesMaster','../notesMasters/notesMaster1.xml'),rel('rId2','slide','../slides/slide'+n+'.xml')))
 })
 const list='<p:sldIdLst>'+ids+'</p:sldIdLst>'
 xml=/<p:sldIdLst/.test(xml)?xml.replace(/<p:sldIdLst(?:\s*\/>|>[\s\S]*?<\/p:sldIdLst>)/,list):xml.replace('<p:sldSz',list+'<p:sldSz')
 put(doc,pres,xml);put(doc,pr,r);put(doc,ct,types)
 const result=save(doc,output);must(result.pages===a.slides.length,'页数错误')
 return {...result,layout:l.name}
}
