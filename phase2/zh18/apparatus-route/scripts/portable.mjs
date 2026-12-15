// Optional SVG-only renderer. No network, shell or dependencies. Caller chooses where to save.
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
function check(ok,msg){if(!ok)throw Error(msg)}
export function inspect(svg,wiring){
  const labels=Array.from(svg.matchAll(/<text\b[^>]*>([^<]+)<\/text>/gu),m=>m[1].trim())
  const absent=[...new Set(wiring.flat())].filter(x=>!labels.includes(esc(x)))
  check(!absent.length,'缺少可编辑文字 '+absent.join('、'))
  check((svg.match(/marker-end=/g)||[]).length===wiring.length,'箭头数与连线数不同')
  return labels.length
}
export function draw({title,source,route,wiring,placement}){
  check([title,source,route].every(x=>typeof x==='string'&&x.trim()),'请给出标题、来源与路线')
  check(Array.isArray(wiring)&&wiring.length>0&&wiring.length<=15,'应提供 1 到 15 条连接')
  const nodes=[],kinds=[],seen=new Set()
  for(const row of wiring){
    check(row.length===3&&row.every(x=>typeof x==='string'&&x.trim()===x&&x.length>0&&x.length<=12),'请提供简短的起点、终点和载体')
    const [u,v,k]=row
    check(u!==v&&!seen.has(JSON.stringify([u,v])),'自环或重复边需要人工审查')
    seen.add(JSON.stringify([u,v]))
    for(const n of [u,v])if(!nodes.includes(n))nodes.push(n)
    if(!kinds.includes(k))kinds.push(k)
  }
  check(nodes.length<=10&&kinds.length<=3,'请将复杂装置拆成多个面板')
  const order=placement||nodes
  check(order.length===nodes.length&&nodes.every(x=>order.includes(x)),'排列须包含所有节点且不重复')
  const W=Math.max(980,order.length*252+64),Y=178+42*wiring.length,H=Y+232
  const colors=['#006E69','#92431B','#2D57B0'],ink='#193049'
  const text=(x,y,s,size=20,c=ink)=>'<text x="'+x+'" y="'+y+'" fill="'+c+'" font-size="'+size+'" text-anchor="middle">'+esc(s)+'</text>'
  const out=['<svg xmlns="http://www.w3.org/2000/svg" font-family="sans-serif" viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'"><rect width="100%" height="100%" fill="white"/>',text(W/2,48,title,30)]
  kinds.forEach((name,i)=>{
    out.push('<defs><marker id="tip'+i+'" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L10 5L0 10Z" fill="'+colors[i]+'"/></marker></defs>',text((i+.5)*W/kinds.length,100,name,21,colors[i]))
  })
  const x=n=>W*(order.indexOf(n)+.5)/order.length
  order.forEach(n=>out.push('<rect x="'+(x(n)-115)+'" y="'+Y+'" width="230" height="86" fill="#ECF5FA" stroke="'+ink+'"/>',text(x(n),Y+51,n,18)))
  const port=(name,i)=>{
    const group=wiring.map(([a,b],j)=>a===name||b===name?j:-1).filter(j=>j>=0)
    return x(name)-105+210*(group.indexOf(i)+1)/(group.length+1)
  }
  const links=wiring.map(([origin,target,carrier],i)=>{
    const a=port(origin,i),b=port(target,i),y=Y-50-42*i,k=kinds.indexOf(carrier)
    out.push('<path id="link'+i+'" d="M'+a+' '+Y+'V'+y+'H'+b+'V'+Y+'" stroke="'+colors[k]+'" stroke-width="3" fill="none" marker-end="url(#tip'+k+')"/>')
    return {origin,target,carrier}
  })
  out.push(text(W/2,Y+143,route,22),text(W/2,Y+194,source,18),'</svg>')
  const svg=out.join('\n')
  inspect(svg,wiring)
  return {svg,links}
}
