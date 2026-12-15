/** JS-only OPC utilities for ordinary, unsigned PPTX archives. Never extracts file paths. */
import fs from 'node:fs'
import {deflateRawSync,inflateRawSync} from 'node:zlib'
import {posix} from 'node:path'
export function must(ok,msg){if(!ok)throw Error(msg)}
const table=Array.from({length:256},(_,c)=>{for(let i=0;i<8;i++)c=c&1?(c>>>1)^0xedb88320:c>>>1;return c})
function crc(b){let c=-1;for(const v of b)c=(c>>>8)^table[(c^v)&255];return (~c)>>>0}
export const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
export const unesc=s=>s.replace(/&(amp|lt|gt|apos|quot|#x[0-9a-fA-F]+|#\d+);/g,(_,v)=>v.startsWith('#')?String.fromCodePoint(v[1]==='x'?parseInt(v.slice(2),16):Number(v.slice(1))):({amp:'&',lt:'<',gt:'>',apos:"'",quot:'"'})[v])
export const attr=(s,n)=>unesc(s.match(new RegExp('(?:^|\\s)'+n+'="([^"]*)"'))?.[1]??'')
export const tags=(s,t)=>[...s.matchAll(new RegExp('<'+t+'(?=[ />])[^>]*>','g'))].map(x=>x[0])
export const text=(doc,k)=>{must(doc.has(k),'缺少部件 '+k);return doc.get(k).toString('utf8')}
export const put=(doc,k,s)=>doc.set(k,Buffer.from(s,'utf8'))
export function open(file){
 const b=fs.readFileSync(file),end=b.lastIndexOf(Buffer.from([80,75,5,6])),doc=new Map()
 must(end>=0&&end+22<=b.length,'PPTX 不是普通 ZIP')
 let p=b.readUInt32LE(end+16),total=0
 for(let i=0;i<b.readUInt16LE(end+10);i++){
  must(b.readUInt32LE(p)===0x02014b50,'不支持 ZIP64 或分卷包')
  const v=n=>b.readUInt16LE(p+n),n=v(28),key=b.toString('utf8',p+46,p+46+n),size=b.readUInt32LE(p+24),method=v(10)
  total+=size
  must(size<96e6&&total<240e6&&!doc.has(key)&&!(v(8)&1)&&[0,8].includes(method),'重复、过大或加密的 PPTX')
  must(!key.startsWith('/')&&!key.includes('\\')&&!key.split('/').includes('..')&&!/^_xmlsignatures/i.test(key),'路径或签名不适用')
  let a=b.readUInt32LE(p+42)
  must(b.readUInt32LE(a)===0x04034b50,'本地 ZIP 头损坏')
  a+=30+b.readUInt16LE(a+26)+b.readUInt16LE(a+28)
  const data=b.subarray(a,a+b.readUInt32LE(p+20)),raw=method?inflateRawSync(data,{maxOutputLength:size+1}):data
  must(raw.length===size&&crc(raw)===b.readUInt32LE(p+16),'CRC 错误 '+key)
  doc.set(key,raw);p+=46+n+v(30)+v(32)
 }
 must(text(doc,'_rels/.rels').includes('/officeDocument"')&&doc.has('ppt/presentation.xml'),'演示文稿关系缺失')
 return doc
}
export function pages(doc){
 const rels=tags(text(doc,'ppt/_rels/presentation.xml.rels'),'Relationship')
 return tags(text(doc,'ppt/presentation.xml'),'p:sldId').map(t=>{
  const r=rels.find(r=>attr(r,'Id')===attr(t,'r:id'))
  must(r&&attr(r,'Type').endsWith('/slide'),'幻灯片引用缺失')
  const path=posix.resolve('/ppt',attr(r,'Target')).slice(1)
  must(doc.has(path),'找不到幻灯片 '+path);return path
 })
}
export function save(doc,file){
 const local=[],directory=[];let off=0,cd=0
 must(doc.size<65535,'部件太多')
 for(const [key,data] of doc){
  const name=Buffer.from(key),raw=deflateRawSync(data,{level:4}),h=Buffer.alloc(30)
  h.writeUInt32LE(0x04034b50);h.writeUInt16LE(20,4);h.writeUInt16LE(2048,6);h.writeUInt16LE(8,8);h.writeUInt16LE(33,12)
  h.writeUInt32LE(crc(data),14);h.writeUInt32LE(raw.length,18);h.writeUInt32LE(data.length,22);h.writeUInt16LE(name.length,26)
  const d=Buffer.alloc(46);d.writeUInt32LE(0x02014b50);d.writeUInt16LE(20,4);h.copy(d,6,4);d.writeUInt32LE(off,42)
  directory.push(d,name);local.push(h,name,raw);off+=30+name.length+raw.length;cd+=46+name.length
 }
 const end=Buffer.alloc(22);end.writeUInt32LE(0x06054b50);end.writeUInt16LE(doc.size,8);end.writeUInt16LE(doc.size,10);end.writeUInt32LE(cd,12);end.writeUInt32LE(off,16)
 fs.writeFileSync(file,Buffer.concat([...local,...directory,end]),{flag:'wx'})
 const actual=open(file);must(actual.size===doc.size&&pages(actual).length===pages(doc).length,'写回页数异常')
 for(const [name,b] of doc)must(actual.get(name)?.equals(b),'回读不一致 '+name)
 return {file,pages:pages(doc).length,parts:actual.size}
}
