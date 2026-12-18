// Parametric thoracic study. Coordinates in anatomical front view.
export function mount(c,kind){
const ctx=c.getContext('2d'),pi=Math.PI,{sin,cos,sqrt}=Math
let seed=456,rand=()=> (seed=seed*16807%2147483647)/2147483647
const [ink,core,hot]=[['#006bcc','#093c88','#d44300'],['#42f6ee','#bcffff','#ff9f67'],['#185c44','#052e25','#dc4119'],['#f9ad87','#fff3df','#ff585a'],['#4533ea','#20137b','#ec1665']][kind]
const original=kind===1
let dots=[],lines=[],paths=[]
function lung(s,t,a,r=1){
 let w=original ? Math.pow(Math.max(0,sin(pi*t**1.37)),.43)*(1.07-.36*t) : Math.pow(Math.max(0,sin(pi*t**2.25)),.38)*(1.22-.33*t),x=cos(a)*w*r,z=sin(a)*w*r
 return [s*(.59-.13*t+.5*x+(s>0?.135: .05)*Math.exp(-((t-.33)**2)/.023)*(1-x)*.5),original ? 1.07-1.98*t+.11*x-.14*z+.09*cos(a*2)*(1-t)**5 : 1.02-1.93*t+.16*x-.14*z-.09*(1-x*x)*(t**6),.67*z+.14*t-.08]
}
function branch(p,q,width,n,s){
 lines.push([p,q,width])
 if(!n)return
 for(let i=0;i<3;i++){
 let a=rand()*pi*2,t=Math.max(.045,Math.min(.96,(1.07-q[1])/1.98+(rand()-.38)*.23))
 let b=lung(s,t,a,.93).map((v,j)=>q[j]+(v-q[j])*.42)
 branch(q,b,width*.58,n-1,s)
 }
}
for(let s of [-1,1]){
 for(let i=0;i<12500;i++){
 let t=rand(),a=rand()*2*pi,r=i%4?1:rand()**.35,p=lung(s,t,a,r)
 dots.push([...p,r,rand(),0])
 }
 for(let j=1;j<78;j++){
 let row=[]
 for(let i=0;i<=72;i++)row.push(lung(s,j/78,i*pi/36))
 paths.push(row)
 }
 let root=[0,-.44,0],q=[s*(original ? .39 : .36),-.14,.02]
 lines.push([root,q,.052])
 for(let j=0;j<8;j++)branch(q,lung(s,.14+j*.1,j*2.4,.33),.023,4,s)
}
for(let j=0;j<(original ? 22 : 21);j++){
 let y=(original ? -1.34 : -1.27)+j*.041
 lines.push([[0,y,0],[0,y+.043,0],.068])
 paths.push(Array.from({length:25},(_,i)=>[.071*cos(i*pi/12),y,.071*sin(i*pi/12)]))
}
let yaw=[-.23,.28,0,-.48,.38][kind],pitch=.04,zoom=1,mode=9,layer=0,id,last=0,slow=1,visible=true,active=true,drag,reduce=matchMedia('(prefers-reduced-motion: reduce)').matches
function draw(ms){
 if(!active||!visible)return
 id=requestAnimationFrame(draw)
 if(ms-last<1000/(drag?45:slow===1?28:16))return
 last=ms
 let start=performance.now(),w=c.clientWidth,h=c.clientHeight,d=Math.min(devicePixelRatio,1.6),scale=Math.min(w/2.65,h/2.85)*zoom
 if(c.width!==Math.round(w*d)||c.height!==Math.round(h*d)){c.width=Math.round(w*d);c.height=Math.round(h*d)}
 ctx.setTransform(d,0,0,d,w*d/2,h*d*.54);ctx.clearRect(-w,-h,w*2,h*2)
 let a=yaw+(reduce||drag?0:sin(ms*.00055)*.075),u=cos(a),v=sin(a),m=cos(pitch),n=sin(pitch)
 function project([x,y,z]){
 let b=z*u-x*v,f=scale*5/(5-b*m-y*n)
 return [(x*u+z*v)*f,(y*m-b*n)*f,b*m+y*n]
 }
 ctx.globalCompositeOperation=kind===1||kind===3?'lighter':'source-over'
 ctx.strokeStyle=ink
 if(layer!==2)for(let row of paths){
 ctx.globalAlpha=row.length<30?.7:.19;ctx.lineWidth=.65;ctx.beginPath()
 for(let p of row){let [x,y]=project(p);ctx.lineTo(x,y)}ctx.stroke()
 }
 if(layer!==1){
 ctx.lineCap='round'
 for(let [p,q,r] of lines){
 let [x,y,z]=project(p),[i,j]=project(q)
 ctx.strokeStyle=core;ctx.globalAlpha=.39+z*.26;ctx.lineWidth=Math.max(.54,r*scale*2)
 ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(i,j);ctx.stroke()
 if(r>.012){ctx.strokeStyle=ink;ctx.globalAlpha=.75;ctx.lineWidth=r*scale;ctx.stroke()}
 }}
 let pulse=reduce?1:.8+.2*sin(ms*.003)
 for(let i=0;i<dots.length;i+=slow){
 let p=dots[i],[x,y,z,r,k]=p,b=Math.abs(x),f=[x<0&&y<-.23,x>0&&y<-.23,x<0&&y>.34,x>0&&y>.34,y>.29,true,b<.49&&Math.abs(y)<.4,b>.81||y>.87||y<-.69,(x+.72)**2+(y+.36)**2<.064||(x-.67)**2+(y-.48)**2<.09|| (x+.53)**2+(y-.63)**2<.03,false][mode]
 let l=p[5]+=((f?1:0)-p[5])*(reduce?1:.14)
 if(layer===2&&l<.03)continue
 let [X,Y,Z]=project(p),sz=(.004+.006*k+.008*l)*scale*sqrt(slow)
 ctx.globalAlpha=Math.min(1,(.21+.17*Z+.18*k)*r+.42*l*pulse);ctx.fillStyle=l>.32?hot:ink;ctx.fillRect(X,Y,sz,sz)
 if(l>.05&&k>.94){ctx.globalAlpha=.034*l*pulse;ctx.beginPath();ctx.arc(X,Y,scale*.071,0,7);ctx.fill()}
 }
 if(performance.now()-start>34)slow=2
}
function control(key){
 if(key==='reset'){yaw=pitch=0;zoom=1}
 if(key==='+'||key==='-')zoom=Math.min(2.8,Math.max(.55,zoom*(key==='+'?1.15:1/1.15)))
 if(key.startsWith('Arrow')){yaw+=key==='ArrowLeft'?-.2:key==='ArrowRight'?.2:0;pitch+=key==='ArrowUp'?-.2:key==='ArrowDown'?.2:0}
}
c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]}
c.onpointermove=e=>{if(drag){yaw+=(e.clientX-drag[0])*.01;pitch+=(e.clientY-drag[1])*.01;drag=[e.clientX,e.clientY]}}
c.onlostpointercapture=()=>drag=null
c.onkeydown=e=>{if(e.key.startsWith('Arrow')||['+','-'].includes(e.key)){e.preventDefault();control(e.key)}}
let observer=new IntersectionObserver(([e])=>{visible=e.isIntersecting;cancelAnimationFrame(id);if(visible)id=requestAnimationFrame(draw)})
observer.observe(c)
return {control,region:i=>mode=i,layers:i=>layer=i,dispose(){active=false;observer.disconnect();cancelAnimationFrame(id)}}
}

