import * as T from './three.module.js'
const V=T.Vector3,pi=Math.PI
// Normalized schematic coordinates. Anterior view, patient right at negative X.
function surface(s,t,a,r=1){
 const u=Math.cos(a),v=Math.sin(a),top=Math.sqrt(Math.max(0,1-(1-t)**5)),base=Math.sqrt(Math.max(0,1-t**16))
 const breadth=(.47+.29*t)*top*base,medial=Math.max(0,-u*r)
 const notch=s===1?.34*Math.exp(-(((t-.68)/.18)**2))*medial*(.63+.37*v):0
 const x=.66+.16*t-.1*Math.sin(t*pi)+breadth*u*r+notch+.1*medial**2*top*base
 const y=1.22-2.45*t-.23*t**3*u*r*base+.12*v*r*t*base-.12*t**3+.18*t**6*(1-r*r)
 return new V(s*x,y,.73*top*base*v*r-.16*t+.08)
}
function lobe(s,index){
 let geo=new T.BufferGeometry(),vertices=[],indices=[],rows=20,cols=48
 for(let j=0;j<=rows;j++)for(let i=0;i<=cols;i++){
 const a=2*pi*i/cols
 let borders=s<0?[0,.37+.11*Math.sin(a),.56+.22*Math.sin(a),1]:[0,.5+.23*Math.sin(a),1]
 let t=T.MathUtils.lerp(borders[index],borders[index+1],j/rows)
 const p=surface(s,t,a,1-.025*Math.exp(-Math.min(j,rows-j)*2))
 vertices.push(...p.toArray())
 let k=j*(cols+1)+i
 if(i*j)indices.push(k-cols-2,k-1,k,k-cols-2,k,k-cols-1)
 }
 geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));geo.setIndex(indices);geo.computeVertexNormals()
 return geo
}
export function anatomy(){
 const lobes=[],air=[],ribs=[]
 for(let s of [-1,1])for(let i=0;i<(s<0?3:2);i++)lobes.push(lobe(s,i))
 function tube(p,q,r){
 let n=q.clone().sub(p).normalize(),x=new V(0,0,1).cross(n).normalize(),y=n.clone().cross(x)
 for(let i=0;i<8;i++){
 function ring(v,a,b){return v.clone().addScaledVector(x,b*Math.cos(a*pi/4)).addScaledVector(y,b*Math.sin(a*pi/4)).toArray()}
 air.push(...ring(p,i,r),...ring(q,i,r*.83),...ring(q,i+1,r*.83),...ring(p,i,r),...ring(q,i+1,r*.83),...ring(p,i+1,r))
 }
 }
 let root=new V(0,.66,0)
 for(let j=0;j<18;j++){
 let y=.66+j*.058
 tube(new V(0,y,0),new V(0,y+.061,0),.096)
 for(let i=0;i<20;i++)for(let b of [i,i+1])ribs.push(.097*Math.cos(b*pi/10),y,.097*Math.sin(b*pi/10))
 }
 function twig(p,q,r,n,angle){
 tube(p,q,r)
 if(!n)return
 for(let sign of [-1,1]){
 let delta=q.clone().sub(p).multiplyScalar(.60)
 let axis=new V(Math.sin(angle),.42,Math.cos(angle)).normalize()
 delta.applyAxisAngle(axis,sign*.57)
 twig(q,q.clone().add(delta),r*.64,n-1,angle+1.4)
 }
 }
 for(let s of [-1,1]){
 let hub=new V(.42*s,s<0?.17:.26,0)
 tube(root,hub,.077)
 let lower=new V(.59*s,-.33,-.06)
 tube(hub,lower,.052)
 for(let i=0;i<14;i++){
 let start=i<7?hub:lower
 let end=surface(s,.09+i*.063,i*2.4,.62)
 twig(start,start.clone().lerp(end,.40),.031,4,i*1.7)
 }}
 const geo=pts=>new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(pts,3))
 const airway=geo(air);airway.computeVertexNormals()
 return {lobes,airway,rings:geo(ribs)}
}
export function mask(i,x,y,z){
 const b=Math.abs(x),upper=y-.18,lower=-y-.27
 const d=[-5,x<0?upper:-5,x>0?upper:-5,x<0?lower:-5,x>0?lower:-5,lower,1,.73-b-.36*Math.abs(y),Math.max(b-1.07,Math.abs(y)-.91,Math.abs(z)-.6),.36-Math.min(Math.hypot(x+.76,y-.63),Math.hypot(x-.83,y+.71),Math.hypot(x+.95,y+.5))][i]
 return T.MathUtils.smoothstep(d,-.15,.15)
}
