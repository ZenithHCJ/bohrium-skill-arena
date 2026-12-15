import {canvas,must} from './canvas.mjs'
const colors=['#087770','#2B5EA7','#B34D24']
export function run({title,source,route,wiring,placement,fontPath},out='delivery'){
 must(Array.isArray(wiring)&&wiring.length>0&&wiring.length<=15,'须提供 1 至 15 条连接')
 const nodes=[],legend=[],pairs=new Set()
 for(const row of wiring){
  must(Array.isArray(row)&&row.length===3&&row.every(v=>typeof v==='string'&&v.trim()===v&&v),'连线需为三个非空字符串')
  const [s,t,c]=row,key=JSON.stringify([s,t])
  must(s!==t&&!pairs.has(key),'自环或重复连线');pairs.add(key)
  for(const n of [s,t])if(!nodes.includes(n))nodes.push(n)
  if(!legend.includes(c))legend.push(c)
 }
 const order=placement||nodes,m=order.length
 must(m===nodes.length&&m<=10&&nodes.every(x=>order.includes(x))&&legend.length<=3,'检查排列、节点数或图例数量')
 const group=new Set([nodes[0]])
 for(const n of nodes)for(const [s,t] of wiring)if(group.has(s)||group.has(t)){group.add(s);group.add(t)}
 must(group.size===m,'子图未连通，请分面绘制')
 must([title,source,route].every(v=>typeof v==='string'&&v.trim()),'请提供标题、路线及来源')
 const cols=Math.ceil(m/2),W=Math.max(1240,cols*300+52),slot=(W-80)/cols,B=slot-68,H=720
 const {box,label,wire,save}=canvas(W,H,fontPath)
 box(0,0,W,H,'#FFFFFF');box(42,30,8,46,'#09766D');label(70,64,title,34,W-108)
 legend.forEach((s,i)=>{let x=50+i*(W-88)/3;box(x,103,32,6,colors[i]);label(x+45,114,s,21,(W-88)/3-62,colors[i])})
 const pos=new Map()
 order.forEach((n,i)=>{
  const top=i<cols,x=40+slot*((top?i:2*cols-i-1)+.5),y=top?161:448
  pos.set(n,{x,y,top});box(x-B/2,y,B,101,'#EAF2F5');box(x-B/2,y,B,5,'#204E6A')
  label(x,y+62,n,24,B-20,'#17304A','middle')
 })
 const edges=wiring.map(([origin,target,carrier],i)=>{
  const a=pos.get(origin),b=pos.get(target)
  const straight=a.top===b.top&&Math.abs(Math.abs(a.x-b.x)-slot)<.1&&!(a.x>b.x&&pairs.has(JSON.stringify([target,origin])))
  return {a,b,origin,target,carrier,straight,id:'e'+(i+1)}
 })
 const turns=edges.filter(e=>!e.straight)
 function port(p,e){
   const g=turns.filter(x=>x.a===p||x.b===p),step=(B-22)/(g.length+1)
   must(step>=18,'接口过密，请分面')
   return [Math.round(p.x-B/2+11+(1+g.indexOf(e))*step)+(p.top?-4:4),p.y+(p.top?101:0)]
 }
 const links=edges.map(e=>{
   const {a,b,carrier,origin,target,id}=e
   let points
   if(e.straight){
    const sign=Math.sign(b.x-a.x)
    points=[[a.x+sign*B/2,a.y+51],[b.x-sign*B/2,b.y+51]]
   }else{
    const p=port(a,e),q=port(b,e),y=282+Math.round(146*(1+turns.indexOf(e))/(turns.length+1))
    points=[p,[p[0],y],[q[0],y],q]
   }
   wire(points,colors[legend.indexOf(carrier)],id)
   return {origin,target,carrier,id,points}
 })
 box(44,590,W-88,64,'#15364E');label(66,631,route,24,W-133,'#FFFFFF');label(46,694,source,19,W-90,'#445A70')
 const result=save(out,{'connections.json':JSON.stringify({source,links,legend,order},null,2)})
 must(result.arrows===wiring.length&&result.texts===3+m+legend.length,'标签或连线缺失')
 return result
}
