import {canvas,must} from './canvas.mjs'
import fs from 'node:fs'
function rows(file){
 const s=fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'').trim().split(/\r?\n/),sep=file.toLowerCase().endsWith('.tsv')?'\t':','
 must(s.shift().trim()===['组别','数值','单位','出处'].join(sep),'需要四列表头 组别 数值 单位 出处')
 return s.map(v=>{const r=v.split(sep).map(c=>c.trim());must(r.length===4&&!v.includes('"'),'带引号或复杂表格请用 Python');return r})
}
export function run({title,question,method,result,condition,limit,source,values,data_file,fontPath},out='delivery'){
 must(!!values!==!!data_file,'仅选 values 或 data_file')
 const data=(values||rows(data_file)).map(row=>{
   must(Array.isArray(row)&&row.length===4&&row.every(x=>x!=null&&String(x).trim()),'每行需要四个字段')
   const [label,raw,unit,source]=row.map(x=>String(x).trim()),value=raw.replace('−','-')
   must(/^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(value)&&Number.isFinite(Number(value)),'数值格式错误')
   return {label,value,unit,source,direction:+value===0?'zero':+value<0?'negative':'positive'}
 })
 must(data.length>0&&data.length<=5&&new Set(data.map(x=>x.unit)).size===1&&new Set(data.map(x=>x.label)).size===data.length,'核对单位与组别')
 must([title,question,method,result,condition,limit,source].every(x=>typeof x==='string'&&x.trim()),'请核对结论、方法、条件与范围')
 const {box,label,save}=canvas(1440,810,fontPath)
 box(0,0,1440,810,'#FFFFFF');box(50,27,8,53,'#05736D');label(80,65,title,34,1280)
 const sections=[['研究问题',question],['方法',method],['比较条件',condition],['适用范围',limit]]
 sections.forEach(([name,s],i)=>{
   const y=150+i*145
   label(56,y,name,22,300,i===3?'#AB4A24':'#08736A')
   const v=s.match(/[a-zA-Z0-9.+%\-]+|./gu)||[],lines=['']
   for(const t of v){if([...lines.at(-1)+t].length>20&&lines.at(-1))lines.push(t);else lines[lines.length-1]+=t}
   must(lines.length<=3,'请精简 '+name);lines.forEach((x,j)=>label(56,y+38+j*31,x,23,490))
 })
 box(590,115,800,99,'#15364E');label(616,176,result,29,745,'#FFFFFF')
 const nums=data.map(x=>+x.value),lo=Math.min(...nums,0),hi=Math.max(...nums,0),scale=v=>880+(v-lo)*330/(hi-lo||1),zero=scale(0)
 label(615,278,'单位  '+data[0].unit,22,500);label(zero,312,'0',18,48,'#435870','middle')
 box(zero,324,2,336,'#91A8B5','baseline')
 data.forEach(({label:name,value},i)=>{
  const y=324+(i+.5)*336/data.length,x=scale(+value)
  label(608,y+7,name,21,242);box(Math.min(zero,x),y-14,Math.abs(x-zero),28,+value<0?'#B24622':'#02756D','bar'+i)
  label(1362,y+7,value,23,132,'#17304A','end')
 })
 label(615,712,'同单位共用零点，条长表示数值大小。',19,745,'#405B6D')
 box(50,748,1335,2,'#C9D6DC');label(54,786,source,19,1320)
 return save(out,{'measurements.json':JSON.stringify(data,null,2)})
}
