const $=s=>document.querySelector(s)
const btn=(id,t)=>'<button data-act="sp-'+id+'">'+t+'</button>'
const modes=['Anatomical','Translucent','Holographic','Wireframe','Point cloud','Bronchial','Lobular','Attention overlay','Blueprint','Hybrid spatial']
const patterns=['No highlight','Right upper','Left upper','Right lower','Left lower','Bilateral lower','Bilateral diffuse','Central','Peripheral','Multifocal']
const select=(id,a,v,p='')=>'<select id="'+id+'" aria-label="'+id+'">'+a.map((x,i)=>'<option value="'+i+'" '+(v===i?'selected':'')+'>'+(p?p+String(i+(p==='R'?1:0)).padStart(2,'0')+' · ':'')+x+'</option>').join('')+'</select>'
const range=(id,name,v)=>'<label>'+name+'<input type=range id="'+id+'" value="'+v+'"></label>'
const check=(id,name,v=true)=>'<label><input id="'+id+'" type=checkbox '+(v?'checked':'')+'> '+name+'</label>'
let stop,act,revision=0
const viewport=()=>'<div class="space"><div class="orbit"></div><canvas tabindex="0" aria-label="Schematic lungs. Drag to rotate. Use arrows or plus and minus." id=atlas></canvas><div id=markers></div><div class=tools>'+btn('minus','−')+btn('front','Reset')+btn('plus','+')+btn('side','Side')+btn('angle','Oblique')+'</div><small id=fps></small></div>'
export function portal(){return '<div class="hero"><section><small><b>●</b> &nbsp; SPATIAL MEDICAL INTELLIGENCE</small><h1>Pulmonary<br><em>holography</em></h1><p>Inspect a chest X-ray, trace the model’s attention and explore the bronchial tree in a separate anatomical atlas.</p><div class=buttons><a class="button primary" href="#scan">↑ &nbsp; Analyze an X-ray</a><button data-act="demo">Explore demonstration &nbsp; →</button></div><p class=fine>Local inference · Three classes · Research and education only</p></section><section><div class=row><small>01 / LUNG ATLAS</small>'+select('pattern',patterns,0,'S')+'</div>'+viewport()+'<div class=row><small>EDUCATIONAL · SCHEMATIC 3D</small><a href="#spatial">Spatial Lab ↗</a></div></section></div>'}
export function lab(c){
 const a=c?.a
 return '<div class=title><div><small>03 / EDUCATIONAL ANATOMICAL VISUALIZATION</small><h1>Hologram Stack</h1></div><a class=button href="#scan">← Original viewer</a></div><div class="studio spatial"><section class="panel controls"><small>OPERATING MODE</small>'+select('operation',['Explore anatomy','Model attention','Simulation'],a?1:0)+select('pattern',patterns,0,'S')+'<p id=meaning></p><small>MATERIAL</small>'+select('material',modes,2,'R')+range('intensity','Highlight intensity',80)+range('alpha','Surface opacity',80)+select('quality',['Eco','Balanced','Ultra'],1)+check('lens','Spatial lens',false)+check('breath','Illustrative breathing',false)+'</section><section class=stage>'+viewport()+'<div class="buttons">'+btn('stack',a?'Collapse stack':'Explode stack')+btn('screen','Full screen')+btn('save','Save PNG')+'</div><p>Separate evidence and schematic layers. No medical registration or patient-specific depth.</p></section><section class=panel><small>ILLUSTRATION / SCHEMATIC</small>'+['Surface','Airways','Hologram','Particles','Labels','Region'].map((x,i)=>check('l'+i,x,i!==3)).join('')+range('air','Airway opacity',95)+range('overlay','Region opacity',78)+range('spacing','Layer separation',68)+select('focus',['All layers','Anatomy','Region',...(c?['Radiograph']:[]),...(a?.cam?['Grad-CAM']:[])],0)+'<hr><small>EVIDENCE / IMAGE SPACE</small>'+(c?check('filmLayer','Radiograph')+range('filmAlpha','Image opacity',88):'<p>Open a scan to add evidence.</p>')+(a?.cam?check('mapLayer','Grad-CAM')+range('mapAlpha','Map opacity',90):'<p>No model map available.</p>')+'</section></div>'
}
export function detach(){revision++;stop?.();stop=act=null}
export function spatialAction(k){act?.(k)}
export async function connect(c,page){
 let key=revision
 const [T,{anatomy,mask}]=await Promise.all([import('./three.module.js'),import('./anatomy.js')])
 if(key!==revision)return
 const canvas=$('#atlas'),lab=page==='spatial',a=c?.a,reduce=matchMedia('(prefers-reduced-motion:reduce)').matches
 const value=(id,d)=>$('#'+id)?+$('#'+id).value:d,flag=(id,d=true)=>$('#'+id)?.checked??d
 let gl=canvas.getContext('webgl2',{antialias:false,alpha:true,preserveDrawingBuffer:true})
 if(!gl){$('.space').innerHTML='<div class=empty>WebGL 2 unavailable. Use the original viewer and 2D attention map.<br><a href="#scan">Open viewer →</a></div>';document.querySelectorAll('.spatial input,.spatial select,.stage button,#pattern').forEach(x=>x.disabled=true);return}
 const renderer=new T.WebGLRenderer({canvas,context:gl,alpha:true}),scene=new T.Scene(),camera=new T.OrthographicCamera(-2,2,2,-2,.1,50)
 camera.position.z=10
 const group=new T.Group(),lungs=new T.Group(),model=anatomy()
 scene.add(group);group.add(lungs)
 const light=new T.DirectionalLight(0xffffff,2.6);light.position.set(-3,4,5);scene.add(light,new T.HemisphereLight(0xdfffff,0x528bd0,1.25))
 function add(g,m,type=T.Mesh,parent=lungs){const o=new type(g,m);parent.add(o);return o}
 const basic={forceSinglePass:true,transparent:true,side:T.DoubleSide,depthWrite:false}
 const tissue=[],halos=[],points=[],regions=[],colors=[0x61beed,0xf0b77e,0x638eda,0x54e0c4,0xa18be5]
 const vert='varying vec3 n;varying vec3 p;void main(){n=normalize(normalMatrix*normal);p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}'
 const frag='varying vec3 n;varying vec3 p;uniform float alpha;uniform vec2 lens;uniform float radius;void main(){if(distance(gl_FragCoord.xy,lens)<radius)discard;float f=pow(1.-abs(normalize(n).z),2.3);float l=.5+.5*sin(p.y*285.);gl_FragColor=vec4(.13+.4*f,.92,1.,alpha*(.055+.79*f+.095*l));}'
 let state=0,angle=-.13,pitch=.02,zoom=1,spacing=0,exploded=!!(lab&&a),drag,frame,visible=true,mode=2,dirty=true,last=0,frames=0,begin=0,adaptive=1,settle=0
 let lens=new T.Vector2(-2000,-2000)
 for(let g of model.lobes){
 let count=g.attributes.position.count
 for(let name of ['amount','goal'])g.setAttribute(name,new T.BufferAttribute(new Float32Array(count),1))
 tissue.push(add(g,new T.MeshStandardMaterial({...basic,roughness:.68})))
 halos.push(add(g,new T.ShaderMaterial({...basic,blending:T.AdditiveBlending,vertexShader:vert,fragmentShader:frag,uniforms:{alpha:{value:.8},lens:{value:lens},radius:{value:0}}})))
 points.push(add(g,new T.PointsMaterial({transparent:true,depthWrite:false,size:1.6,color:0x85fff6,sizeAttenuation:false}),T.Points))
 let region=add(g,new T.ShaderMaterial({...basic,uniforms:{opacity:{value:.7},intensity:{value:.7}},vertexShader:'attribute float amount; varying float v;void main(){v=amount;gl_Position=projectionMatrix*modelViewMatrix*vec4(position*1.016,1.);}',fragmentShader:'varying float v;uniform float opacity;uniform float intensity;void main(){gl_FragColor=vec4(1.,.29+.44*intensity,.17,v*opacity*intensity);}'}))
 region.renderOrder=5;regions.push(region)
 }
 let bronch=add(model.airway,new T.MeshStandardMaterial({...basic,color:0xaffff5,emissive:0x145b68})),rings=add(model.rings,new T.LineBasicMaterial({transparent:true,color:0xffffff}),T.LineSegments)
 const planes=[]
 if(lab&&c)for(let [i,src] of [c.url,a?.cam].entries()){
 if(!src)continue
 let tex=new T.TextureLoader().load(src,()=>dirty=true);tex.colorSpace=T.SRGBColorSpace
 let ratio=c.w/c.h
 let plane=add(new T.PlaneGeometry(2.95*Math.min(1,ratio),2.95*Math.min(1,1/ratio)),new T.MeshBasicMaterial({...basic,map:tex}),T.Mesh,group)
 plane.renderOrder=i-3;planes.push(plane)
 }
 for(let mesh of [...tissue,...regions,...halos,bronch])mesh.material.forceSinglePass=true
 let labels=[['R',-1.62,.14,0],['L',1.62,.14,0],['Trachea',.36,1.45,0],['Bronchi',0,.23,.4],['R · upper',-.8,.79,.35],['R · middle',-.88,.01,.7],['R · lower',-.9,-.83,.4],['L · upper',.85,.81,.35],['L · lower',.95,-.86,.5]]
 $('#markers').innerHTML=labels.map(x=>'<small>'+x[0]+'</small>').join('')
 function settings(event){
 let op=value('operation',0)
 if(lab){
 $('#pattern').disabled=op===1
 $('#meaning').textContent=op===1?'3D mapping disabled. Orientation is unverified. '+(a?.summary?'Image upper half '+(a.summary.upper*100).toFixed(1)+'% of positive weight. See Intelligence for the 2D map.':'No positive map available.'):op===2?'Simulated pattern. Excluded from reports.':'Manually selected region on generic anatomy.'
 if(event?.target.id==='material'){
 $('#lens').checked=false
 mode=value('material',2)
 ;[![4,5].includes(mode),![0,3,4,6].includes(mode),[2,9].includes(mode),[4,9].includes(mode),true,true].forEach((v,i)=>$('#l'+i).checked=v)
 }
 if(event?.target.id==='operation'){
 exploded=op===1
 for(let name of ['filmLayer','mapLayer'])if($('#'+name))$('#'+name).checked=op===1
 $('#focus').value=0
 }
 if(event?.target.id==='quality')adaptive=1
 if(event?.target.id==='lens'&&flag('lens')){lens.set(canvas.width/2,canvas.height/2);$('#l2').checked=true}
 if(flag('lens',false))$('#l2').checked=true
 }
 state=op===1?0:value('pattern',0)
 for(let g of model.lobes){
 const {position:p,goal}=g.attributes
 for(let i=0;i<p.count;i++)goal.array[i]=mask(state,p.getX(i),p.getY(i),p.getZ(i))
 }
 settle=reduce?1:17;dirty=true
 }
 settings()
 const host=canvas.closest('.studio,.hero')
 host.oninput=settings
 function resize(){
 let w=canvas.clientWidth,h=canvas.clientHeight
 if(!w||!h)return
 renderer.setPixelRatio(Math.min(devicePixelRatio,[.8,1.35,2][value('quality',1)]*adaptive))
 renderer.setSize(w,h,false);dirty=true
 }
 const ro=new ResizeObserver(resize);ro.observe(canvas);resize()
 let io=new IntersectionObserver(([e])=>{visible=e.isIntersecting;dirty=true});io.observe(canvas)
 function draw(t){
 let breath=flag('breath',false)&&!reduce
 let moving=breath||(!lab&&!reduce&&!drag)
 if(!dirty&&!settle&&!moving)return
 let w=canvas.clientWidth,h=canvas.clientHeight
 if(!w||!h)return
 const focus=value('focus',0),dim=i=>focus===0||focus===i?1:.14
 const target=exploded?value('spacing',68)/100:0
 if(lab)$('[data-act="sp-stack"]').textContent=exploded?'Collapse stack':'Explode stack'
 spacing+=(target-spacing)*(reduce?1:.24)
 if(Math.abs(spacing-target)<.006)spacing=target
 dirty=spacing!==target
 let aspect=w/h,span=Math.max(1.84,1.86/aspect)*(1+.47*spacing)/zoom
 Object.assign(camera,{top:span,bottom:-span,left:-span*aspect,right:span*aspect});camera.updateProjectionMatrix()
 group.rotation.set(pitch,angle+(moving&&!lab?.105*Math.sin(t*.00054):0),0,'YXZ')
 lungs.scale.setScalar(breath?1+.018*Math.sin(t*.0019):1)
 lungs.position.set(planes.length?spacing*1.3:0,spacing*.2,0)
 planes.forEach((o,i)=>{o.visible=flag(i?'mapLayer':'filmLayer');o.material.opacity=value(i?'mapAlpha':'filmAlpha',90)/100*dim(i+3);o.position.set(spacing*(i?-.35:-2.15),-spacing*(i?.15:.45),-1.05-(2-i)*spacing)})
 let alpha=value('alpha',85)/100*dim(1)
 let useLens=flag('lens',false)
 canvas.style.cursor=useLens?'crosshair':'grab'
 for(let i=0;i<5;i++){
 let mesh=tissue[i],halo=halos[i],dots=points[i],region=regions[i],m=mesh.material
 mesh.visible=flag('l0')&&(lab||adaptive>.6);m.wireframe=mode===3||mode===8
 m.color.setHex(mode===6?colors[i]:mode===0?0xd58986:mode===8?0x78baff:0x21869b)
 m.opacity=alpha*[1,.36,.105,.54,.12,.09,1,.24,.42,.21][mode]
 m.depthWrite=[0,6].includes(mode)&&focus!==2
 halo.visible=flag('l2');halo.material.uniforms.alpha.value=alpha;halo.material.uniforms.radius.value=useLens?Math.min(w,h)*.19*renderer.getPixelRatio():0
 dots.visible=flag('l3',!lab);dots.material.opacity=alpha*(mode===4?.91:.37)
 region.visible=flag('l5');region.position.z=spacing*.95;region.position.x=-spacing*.6
 region.material.uniforms.opacity.value=value('overlay',78)/100*dim(2)
 region.material.uniforms.intensity.value=value('intensity',80)/100
 if(settle){
 let {amount,goal}=mesh.geometry.attributes
 for(let j=0;j<amount.count;j++)amount.array[j]+=(goal.array[j]-amount.array[j])*(settle===1?1:.23)
 amount.needsUpdate=true
 }
 }
 if(settle)settle--
 rings.visible=bronch.visible=flag('l1');rings.material.opacity=bronch.material.opacity=value('air',92)/100*dim(1)
 canvas.parentElement.classList.toggle('blueprint',mode===8)
 renderer.render(scene,camera)
 Array.from($('#markers').children).forEach((el,i)=>{
 el.hidden=!flag('l4')||((i===2||i===3)&&!flag('l1'))||i>=2&&!(lab&&(mode===6||mode===8||mode===5))||i>=4&&mode===5
 const v=new T.Vector3(...labels[i].slice(1)).applyMatrix4(lungs.matrixWorld).project(camera)
 el.style.left=T.MathUtils.clamp((v.x+1)*50,5,95)+'%';el.style.top=((1-v.y)*h/2)+"px"
 })
 if(t-last>850){frames=0;begin=t}
 last=t;frames++
 if(t-begin>950){
 let fps=Math.round((frames-1)*1000/(t-begin))
 $('#fps').textContent=fps+' FPS · WEBGL 2'
 if(fps<26&&adaptive>.40){adaptive*=.68;resize()}
 frames=0;begin=t
 }
 }
 function animate(t){frame=requestAnimationFrame(animate);if(visible&&!document.hidden&&t-last>=(value('quality',1)===0?31:14))draw(t)}
 frame=requestAnimationFrame(animate)
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]}
 canvas.onpointermove=e=>{
 if(flag('lens',false)){let r=canvas.getBoundingClientRect();lens.set((e.clientX-r.left)*canvas.width/r.width,(r.bottom-e.clientY)*canvas.height/r.height);dirty=true}
 if(drag){angle+=(e.clientX-drag[0])*.009;pitch+=(e.clientY-drag[1])*.009;drag=[e.clientX,e.clientY];dirty=true}
 }
 canvas.onlostpointercapture=()=>drag=null
 canvas.onwheel=e=>{e.preventDefault();act(e.deltaY>0?'minus':'plus')}
 canvas.onkeydown=e=>{if(['ArrowLeft','ArrowRight','ArrowDown','ArrowUp','+','-'].includes(e.key)){e.preventDefault();act(e.key==='+'?'plus':e.key==='-'?'minus':e.key)}}
 act=k=>{
 if(k==='plus'||k==='minus')zoom=T.MathUtils.clamp(zoom*(k==='plus'?1.15:1/1.15),.4,3)
 if(k==='front'){angle=pitch=0;zoom=1}
 if(k==='angle'){angle=-.65;pitch=.2}
 if(k==='side'){angle=Math.PI/2;pitch=0}
 if(k==='stack'){exploded=!exploded;if(exploded){angle=-.33;pitch=.12}}
 if(k.startsWith('Arrow')){angle+=k==='ArrowLeft'?-.2:k==='ArrowRight'?.2:0;pitch+=k==='ArrowUp'?-.2:k==='ArrowDown'?.2:0}
 if(k==='screen')document.fullscreenElement?document.exitFullscreen():$('.stage').requestFullscreen()
 if(k==='save'){
 dirty=true;draw(performance.now())
 let out=document.createElement('canvas');out.width=canvas.width;out.height=canvas.height+50
 let ctx=out.getContext('2d');ctx.fillStyle='#050d14';ctx.fillRect(0,0,out.width,out.height);ctx.drawImage(canvas,0,0);ctx.fillStyle='white';ctx.font='12px monospace';ctx.fillText('RADAR-X / RESEARCH ONLY / SCHEMATIC',8,canvas.height+18);ctx.fillText('No registration · '+patterns[state],8,canvas.height+36)
 let link=document.createElement('a');link.href=out.toDataURL();link.download='radar-spatial.png';link.click()
 }
 dirty=true
 }
 function qualityResize(e){if(e.target.id==='quality')resize()}
 host.addEventListener('input',qualityResize)
 stop=()=>{cancelAnimationFrame(frame);io.disconnect();ro.disconnect();host.removeEventListener('input',qualityResize);scene.traverse(o=>{o.geometry?.dispose();o.material?.map?.dispose();o.material?.dispose()});renderer.dispose();renderer.forceContextLoss()}
}
