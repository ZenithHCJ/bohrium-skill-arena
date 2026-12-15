/** Offline SVG + portable PNG/PDF. Reads a local TrueType outline font. No child process, font copying or network. */
import fs from 'node:fs'
import {deflateSync} from 'node:zlib'
import {join} from 'node:path'
export function must(ok,message){if(!ok)throw Error(message)}
export const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const bytes=s=>Buffer.from(s,'latin1')
function font(file){
 const b=fs.readFileSync(file),u=n=>b.readUInt16BE(n),i=n=>b.readInt16BE(n),l=n=>b.readUInt32BE(n)
 const start=b.toString('ascii',0,4)==='ttcf'?l(12):0,t={}
 for(let n=0;n<u(start+4);n++){let p=start+12+n*16;t[b.toString('ascii',p,p+4)]=l(p+8)}
 must(t.glyf&&t.cmap&&t.loca,'请选择含 glyf 的 TrueType 中文字体')
 const em=u(t.head+18),long=i(t.head+50),h=u(t.hhea+34)
 let fmt
 for(let j=0;j<u(t.cmap+2);j++){
  const p=t.cmap+l(t.cmap+8+8*j)
  if(u(p)===4){fmt=p;if(u(t.cmap+4+8*j)===3)break}
 }
 must(fmt,'缺少 BMP 编码表')
 const seg=u(fmt+6)/2,end=fmt+14,begin=end+2*seg+2,delta=begin+2*seg,range=delta+2*seg
 function glyph(c){
   let a=0,d=seg-1
   while(a<d){let m=(a+d)>>1;if(u(end+2*m)<c)a=m+1;else d=m}
   const k=2*a,p=range+k,lo=u(begin+k)
   if(c<lo||c>65535)return 0
   const v=u(p)?u(p+u(p)+2*(c-lo)):c
   return v?(v+i(delta+k))&65535:0
 }
 const offset=id=>t.glyf+(long?l(t.loca+4*id):u(t.loca+2*id)*2)
 const mid=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2,1]
 function outlines(id,depth=0){
  must(depth<8,'字体复合轮廓过深')
  let p=offset(id);if(p===offset(id+1))return []
  const n=i(p);p+=10;const paths=[]
  if(n<0){
    let flags
    do{
      flags=u(p);let sub=u(p+2);p+=4
      const wide=flags&1,dx=wide?i(p):b.readInt8(p),dy=wide?i(p+2):b.readInt8(p+1)
      p+=wide?4:2;must(flags&2,'字体不支持复合点锚定')
      let xx=1,yy=1,xy=0,yx=0
      const frac=()=>{const v=i(p);p+=2;return v/16384}
      if(flags&8)xx=yy=frac()
      if(flags&64){xx=frac();yy=frac()}
      if(flags&128){xx=frac();xy=frac();yx=frac();yy=frac()}
      for(const subpath of outlines(sub,depth+1))paths.push(subpath.map(([x,y])=>[x*xx+y*yx+dx,y*yy+x*xy+dy]))
    }while(flags&32)
    return paths
  }
  if(!n)return []
  let ends=Array.from({length:n},(_,j)=>u(p+j*2));p+=2*n;p+=2+u(p)
  const flags=[]
  while(flags.length<=ends.at(-1)){let f=b[p++],r=f&8?b[p++]:0;while(r-->=0)flags.push(f)}
  function read(short,same){
   let x=0
   return flags.map(f=>{if(f&short)x+=b[p++]*(f&same?1:-1);else if(!(f&same)){x+=i(p);p+=2}return x})
  }
  const xs=read(2,16),ys=read(4,32)
  let base=0
  for(let end of ends){
    let a=[]
    for(let j=base;j<=end;j++)a.push([xs[j],ys[j],flags[j]&1])
    base=end+1
    if(!a[0][2]){if(a.at(-1)[2])a.unshift(a.pop());else a.unshift(mid(a[0],a.at(-1)))}
    let path=[a[0]]
    for(let j=1;j<a.length;j++){
     const v=a[j]
     if(v[2])path.push(v)
     else{
       const first=path.at(-1),q=a[(j+1)%a.length],last=q[2]?q:mid(v,q)
       for(let m=1;m<=5;m++){let f=m/5;path.push([0,1].map(k=>(1-f)**2*first[k]+2*f*(1-f)*v[k]+f*f*last[k]))}
       if(q[2])j++
     }
    }
    paths.push(path)
  }
  return paths
 }
 const cache=new Map()
 return s=>Array.from(s,c=>{
   if(!cache.has(c)){
    const id=glyph(c.codePointAt(0));must(id,'字体缺字 '+c)
    cache.set(c,{w:u(t.hmtx+4*Math.min(h-1,id))/em,paths:outlines(id).map(a=>a.map(([x,y])=>[x/em,-y/em]))})
   }
   return cache.get(c)
 })
}
function int(n){const a=Buffer.alloc(4);a.writeUInt32BE(n>>>0);return a}
const crcTable=Array.from({length:256},(_,v)=>{for(let j=0;j<8;j++)v=(v>>>1)^(v&1?0xedb88320:0);return v})
function chunk(key,b){
 const x=Buffer.concat([bytes(key),b]);let n=-1;for(const v of x)n=(n>>>8)^crcTable[(n^v)&255]
 return Buffer.concat([int(b.length),x,int(~n)])
}
function image(rgb,w,h){
 const scan=Buffer.alloc((w*3+1)*h)
 for(let i=0;i<h;i++)rgb.copy(scan,1+(w*3+1)*i,w*3*i,w*3*(i+1))
 const png=Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',Buffer.concat([int(w),int(h),Buffer.from([8,2,0,0,0])])),chunk('IDAT',deflateSync(scan)),chunk('IEND',Buffer.alloc(0))])
 const chunks=[bytes('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n')],index=[0];let total=chunks[0].length
 function obj(s,data){
  index.push(total);const b=Buffer.concat([bytes((index.length-1)+' 0 obj\n<<'+s+(data?' /Length '+data.length+'>>\nstream\n':'>>\n')),data||Buffer.alloc(0),bytes((data?'\nendstream\n':'')+'endobj\n')]);chunks.push(b);total+=b.length
 }
 const a=w/2,b=h/2
 obj('/Type /Catalog /Pages 2 0 R');obj('/Type /Pages /Kids [3 0 R] /Count 1')
 obj('/Type /Page /Parent 2 0 R /MediaBox [0 0 '+a+' '+b+'] /Resources << /XObject << /Img 4 0 R >> >> /Contents 5 0 R')
 obj('/Type /XObject /Subtype /Image /Width '+w+' /Height '+h+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode',deflateSync(rgb))
 obj('',bytes('q '+a+' 0 0 '+b+' 0 0 cm /Img Do Q'))
 chunks.push(bytes('xref\n0 6\n0000000000 65535 f \n'+index.slice(1).map(v=>String(v).padStart(10,'0')+' 00000 n \n').join('')+'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+total+'\n%%EOF\n'))
 return {png,pdf:Buffer.concat(chunks)}
}
export function canvas(w,h,fontPath){
 must(Number.isInteger(w)&&Number.isInteger(h)&&w>0&&h>0&&w*h<3600000,'请拆分大图')
 const face=font(fontPath||['C:/Windows/Fonts/simhei.ttf','C:/Windows/Fonts/Deng.ttf','C:/Windows/Fonts/msyh.ttc'].find(f=>fs.existsSync(f))||'请指定 fontPath')
 const W=w*2,H=h*2,pixels=Buffer.alloc(W*H*3,255)
 const svg=['<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" font-family="SimHei, Microsoft YaHei, sans-serif">']
 function fill(outlines,c){
  const rows=new Map(),color=parseInt(c.slice(1),16)
  for(const a of outlines){
   for(let j=0;j<a.length;j++){
    const [x,y]=a[j],[X,Y]=a[(j+1)%a.length]
    for(let k=Math.max(0,Math.ceil(2*Math.min(y,Y)-.5));k<Math.min(H,2*Math.max(y,Y)-.5);k++){
     const at=x*2+(k+.5-2*y)*(X-x)/(Y-y)
     if(!rows.has(k))rows.set(k,[])
     rows.get(k).push(at)
    }
   }
  }
  for(const [row,v] of rows){
   v.sort((a,b)=>a-b)
   for(let j=0;j+1<v.length;j+=2)for(let i=Math.max(0,Math.ceil(v[j]-.5));i<Math.min(W,v[j+1]-.5);i++){
    let k=(row*W+i)*3;pixels[k]=color>>16;pixels[k+1]=color>>8;pixels[k+2]=color
   }
  }
 }
 function poly(a,c,id=''){fill([a],c);svg.push('<polygon '+(id?'id="'+id+'" ':'')+'points="'+a.map(x=>x.join(',')).join(' ')+'" fill="'+c+'"/>')}
 function box(x,y,b,d,c,id=''){fill([[[x,y],[x+b,y],[x+b,y+d],[x,y+d]]],c);svg.push('<rect '+(id?'id="'+id+'" ':'')+'x="'+x+'" y="'+y+'" width="'+b+'" height="'+d+'" fill="'+c+'"/>')}
 function wire(pts,c,id){
   svg.push('<polyline id="'+id+'" points="'+pts.map(x=>x.join(',')).join(' ')+'" stroke="'+c+'" stroke-width="3" fill="none"/>')
   for(let j=1;j<pts.length;j++){
    let [x,y]=pts[j-1],[X,Y]=pts[j],a=Math.min(x,X)-1.5,b=Math.min(y,Y)-1.5,u=Math.max(x,X)+1.5,v=Math.max(y,Y)+1.5
    must(x===X||y===Y,'非正交连接');fill([[[a,b],[u,b],[u,v],[a,v]]],c)
   }
   const [x,y]=pts.at(-1),[u,v]=pts.at(-2),dx=Math.sign(x-u),dy=Math.sign(y-v)
   poly([[x,y],[x-14*dx+7*dy,y-14*dy-7*dx],[x-14*dx-7*dy,y-14*dy+7*dx]],c,id+'-tip')
 }
 function label(x,y,s,size,max,c='#17304A',align='start'){
   s=String(s).trim();must(s&&!/[\x00-\x1f]/.test(s),'空标签或换行')
   const chars=face(s),width=chars.reduce((n,g)=>n+g.w,0)
   size=Math.min(size,Math.floor(max/Math.max(.1,width)))
   must(size>=15,'标签过长，请缩写 '+s)
   const length=width*size;let xpos=x-(align==='middle'?length/2:align==='end'?length:0)
   must(xpos>=-1&&xpos+length<w+1&&y>=size&&y+size*.25<h,'文字超出图幅')
   for(const g of chars){fill(g.paths.map(a=>a.map(([u,v])=>[xpos+size*u,y+size*v])),c);xpos+=size*g.w}
   svg.push('<text x="'+x+'" y="'+y+'" font-size="'+size+'" text-anchor="'+align+'" textLength="'+length+'" lengthAdjust="spacingAndGlyphs" fill="'+c+'">'+escapeText(s)+'</text>')
 }
 function save(dir,extra){
  const data=image(pixels,W,H),out={'figure.svg':svg.join('\n')+'\n</svg>','figure.png':data.png,'figure.pdf':data.pdf,...extra}
  fs.mkdirSync(dir,{recursive:true})
  for(const k in out)must(!fs.existsSync(join(dir,k)),'文件已存在，请换输出目录 '+k)
  for(const [k,b] of Object.entries(out))fs.writeFileSync(join(dir,k),b,{flag:'wx'})
  const read=fs.readFileSync(join(dir,'figure.svg'),'utf8')
  must(read===out['figure.svg']&&fs.readFileSync(join(dir,'figure.png')).equals(data.png)&&fs.readFileSync(join(dir,'figure.pdf')).equals(data.pdf),'落盘不一致')
  return {dir,files:Object.keys(out),texts:(read.match(/<text /g)||[]).length,arrows:(read.match(/<polyline /g)||[]).length,pixels:[W,H],pdf:'raster'}
 }
 return {box,wire,label,save}
}
