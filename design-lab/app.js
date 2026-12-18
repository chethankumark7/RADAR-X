const $=s=>document.querySelector(s),app=$('#app'),dialog=$('dialog'),file=$('input')
const names=['Clinical Intelligence','Holographic Intelligence','Research Laboratory','Cinematic Intelligence','Pulmonary Press'],letters='ABCDE'
const notes=['Keeps image, scores and explanation together. Best for repeated reviews, with less space for 3D.','Places anatomy at the center. Excellent for teaching, with an extra step to inspect the film.','Pairs a large film with a score ledger. Best for comparing evidence, denser on phones.','Uses a dark viewing room and a guided sequence. Strong for presentations, slower for quick comparisons.','Treats each study as an illustrated journal spread. Memorable for outreach, less familiar as a workstation.']
const regions=['Right upper','Left upper','Right lower','Left lower','Bilateral lower','Bilateral diffuse','Central','Peripheral','Multifocal','No highlight']
const cases=[['Other Pneumonia',8,[7,11,82]],['COVID-19',4,[8,76,16]],['Normal',9,[91,3,6]]]
let k=0,page='home',model,source='',sample=0,region=8,heat=false,size=1,rev=0
const btn=(id,t,cl='')=>'<button class="'+cl+'" data-do="'+id+'">'+t+'</button>'
const logo='<strong class=logo><i></i>RADAR-X</strong>'
const options=(a,b)=>a.map((v,i)=>'<option '+(i===b?'selected':'')+' value='+i+'>'+v+'</option>').join('')
const chooser=()=>'<select aria-label="Switch concept" id=concept>'+options(names.map((v,i)=>letters[i]+' / '+v),k)+'</select>'
function gallery(){
app.className='gallery'
app.innerHTML='<header>'+logo+'<small>RX-DESIGN-001 &nbsp; / &nbsp; 05 STUDIES</small>'+btn('compare','Compare designs ↗')+'</header><section><small>DESIGN LAB &nbsp; / &nbsp; DENSENET121</small><h1>Five views of one scan.</h1><p>Explore the same simulated chest X-ray workflow in five interactive prototypes.</p></section><main>'+names.map((v,i)=>'<article><a href="#'+letters[i]+'/home"><img alt="'+v+' preview" src="shots/'+letters[i]+'.jpg"></a><h2>'+letters[i]+' &nbsp; '+v+'</h2><p>'+notes[i]+'</p><footer><a href="#'+letters[i]+'/home">Open concept ↗</a><a href="#'+letters[i]+'/scan">Workspace →</a>'+btn('full'+i,'Full screen')+'</footer></article>').join('')+'</main>'
}
function anatomy(){
return '<div class=anatomy><div class=orbits></div><canvas tabindex=0 aria-label="3D lungs. Drag or use arrow keys to rotate."></canvas><small class=side>R</small><small class="side other">L</small><div class=tools>'+btn('-','−')+btn('reset','Reset')+btn('+','+')+'<select aria-label="Anatomy layers" id=layers>'+options(['All layers','Surface','Airways'],0)+'</select></div><small class=caption>DRAG TO ROTATE · EDUCATIONAL 3D · GENERIC ANATOMY</small></div>'
}
const regionMenu=()=>'<label>Highlight <select id=region>'+options(regions,region)+'</select></label>'
const action=()=>'<div class=actions>'+btn('upload','↑ &nbsp; Upload X-ray','primary')+btn('scan','Explore demo &nbsp; →')+'</div>'
function home(){
let intro='<div class=intro><small><b>●</b> &nbsp; '+['RESEARCH WORKSTATION','SPATIAL IMAGING SYSTEM','FIG. 01 / CLASSIFICATION PROTOCOL','A STUDY IN PULMONARY AI','VOLUME 01 &nbsp; • &nbsp; FIELD NOTES'][k]+'</small><h1>'+['Chest X-ray<br><em>intelligence.</em>','Pulmonary<br><em>holography</em>','The anatomy<br>of <em>evidence.</em>','Beneath<br><em>the surface.</em>','The Lung<br><em>Index</em>'][k]+'</h1><p>'+['Inspect a chest radiograph, compare three class scores and trace simulated model attention.','Move between a chest film and a spatial atlas of model attention. Rotate the lungs to explore each region.','Explore how a DenseNet121 experiment connects a radiograph, a class distribution and an attention map.','Follow a chest X-ray from its first impression to the regions that shape a prediction.','An interactive field guide to chest X-ray classification. Read the film, unfold the evidence and explore the anatomy.'][k]+'</p>'+action()+'</div>'
let figure='<figure><figcaption><small>FIG 01 &nbsp; / &nbsp; LUNG ATLAS</small>'+regionMenu()+'</figcaption>'+anatomy()+'</figure>'
let strip='<aside><small>01 &nbsp; / &nbsp; INPUT</small><strong>Chest X-ray</strong><small>02 &nbsp; / &nbsp; NETWORK</small><strong>DenseNet121</strong><small>03 &nbsp; / &nbsp; EVIDENCE</small><strong>Grad-CAM</strong></aside>'
return '<main class=home>'+intro+figure+strip+'</main>'
}
function film(){
return '<section class=film><div class=row>'+btn('original','Original',heat?'':'on')+btn('heat','Grad-CAM',heat?'on':'')+btn('zoom','Zoom '+size+'×')+'</div><div class=image><div class=plate style="transform:scale('+size+')"><img alt="Chest radiograph" src="'+(source||'chest.png')+'">'+(heat?'<div class="map m'+sample+'"></div>':'')+'</div></div><small>'+(source?'LOCAL IMAGE':'CC0 · STILLWATERISING')+' / '+(heat?'ILLUSTRATIVE OVERLAY ONLY':'ORIGINAL VIEW')+'</small></section>'
}
function scores(){
return '<div class=scores><small>SIMULATED CLASSIFICATION</small><h2>'+cases[sample][0]+'</h2>'+['Normal','COVID-19','Other Pneumonia'].map((v,i)=>'<div class=score>'+v+'<strong>'+cases[sample][2][i]+'%</strong><meter min=0 max=100 value='+cases[sample][2][i]+'></meter></div>').join('')+'<p>Mock calibrated scores · No fitted calibration or trained model.</p></div>'
}
const explanation=()=>['The sample overlay has separated peaks in the upper right and lower fields. The mock distribution favors Other Pneumonia.','The example emphasizes both lower fields. The COVID-19 score is scripted and cannot distinguish causes.','The Normal example has no focal highlight. An empty map cannot exclude disease.'][sample]+' These patterns are preset and independent of the displayed film.'
function workspace(){
let detail='<section class=detail>'+scores()+'<h3>Reading the example</h3><p>'+explanation()+'</p>'+btn('report','Preview report ↗')+btn('ask','Ask assistant')+'</section>'
let atlas='<section class=atlas>'+regionMenu()+anatomy()+'<p>Approximate anatomy only. No 3D reconstruction from the film.</p></section>'
return '<main class=work><div class=row><h2>'+(source?'Local preview':'Study RX-00'+(sample+1))+'</h2><select aria-label="Demo case" id=sample>'+options(cases.map(x=>'Demo · '+x[0]),sample)+'</select>'+btn('upload','↑ Upload')+btn(page==='atlas'?'scan':'atlas',page==='atlas'?'View X-ray':'3D atlas','primary')+'</div><div class=grid>'+(page==='atlas'?atlas:film())+detail+'</div></main>'
}
async function render(){
 let r=++rev;model?.dispose();model=null;dialog.close()
 let [id,p]=location.hash.slice(1).split('/')
 if(!id||!letters.includes(id)){window.scrollTo(0,0);return gallery()}
 k=letters.indexOf(id);page=p||'home';app.className='theme '+id
 let nav=['home','scan','atlas','report','ask'].map((v,i)=>btn(v,[['Overview','Analysis','Anatomy','Report','Assistant'],['Portal','Scan','Spatial','Export','Copilot'],['Abstract','Experiment','Atlas','Findings','Discuss'],['Intro','Film','3D','Summary','Guide'],['Cover','Plate I','Plate II','Notes','Ask']][k][i],page===v?'on':'')).join('')
 app.innerHTML='<header>'+btn('gallery',logo)+'<nav>'+nav+'</nav>'+chooser()+'</header>'+(page==='home'?home():workspace())+'<footer>'+btn('gallery','← Gallery')+'<small>DEMO ONLY · DENSENET121 AWAITING TRAINING · NO CLINICAL USE</small>'+btn('full','Full screen ⛶')+'</footer>'
 window.scrollTo(0,0)
 if($('canvas')){let {mount}=await import('./lung.js');if(rev!==r)return;model=mount($('canvas'),k);let initial=page==='home'?[9,9,6,9,8][k]:region;model.region(initial);$('#region').value=initial}
}
function modal(title,body){
 dialog.className=letters[k];dialog.innerHTML='<div class=row><h2>'+title+'</h2>'+btn('close','Close ×')+'</div>'+body;dialog.showModal()
}
function upload(){
modal('Open a chest film','<div class=drop><h3>Drop a PNG or JPEG here</h3><p>Use a de-identified image. It stays in this browser tab. Results and overlays are scripted, even for your image.</p>'+btn('choose','Choose file','primary')+btn('demo','Use sample film')+'<p role=status></p></div>')
let d=$('.drop');d.ondragover=e=>e.preventDefault();d.ondrop=e=>{e.preventDefault();read(e.dataTransfer.files[0])}
}
async function read(f){
if(!f)return
let url=URL.createObjectURL(f),im=new Image();im.src=url
try{if(!['image/png','image/jpeg'].includes(f.type))throw Error();await im.decode()}catch{URL.revokeObjectURL(url);return $('[role=status]').textContent='Choose a valid PNG or JPEG.'}
if(source)URL.revokeObjectURL(source);source=url;heat=false;size=1;go('scan')
}
file.onchange=()=>{read(file.files[0]);file.value=''}
function go(p){let hash=letters[k]+'/'+p;if(location.hash==='#'+hash)render();else location.hash=hash}
document.onchange=e=>{
let v=+e.target.value
switch(e.target.id){
case 'concept':k=v;go(page);break
case 'region':if(page!=='home')region=v;model?.region(v);break
case 'layers':model?.layers(v);break
case 'sample':sample=v;region=cases[v][1];render()
}}
document.onclick=e=>{
let a=e.target.closest('button')?.dataset.do;if(!a)return
if(a.startsWith('full')){if(a.length>4){k=+a[4];go('home')}if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen?.().catch(()=>{});return}
switch(a){
case 'gallery':location.hash='';break
case 'compare':modal('Design comparison',names.map((n,i)=>'<h3>'+letters[i]+' / '+n+'</h3><p>'+notes[i]+'</p>').join('')+'<strong>Recommendation · A for everyday research review.</strong>');break
case 'home':case 'scan':case 'atlas':go(a);break
case 'close':dialog.close();break
case 'upload':upload();break
case 'choose':file.click();break
case 'demo':if(source)URL.revokeObjectURL(source);source='';heat=false;size=1;go('scan');break
case 'original':case 'heat':heat=a==='heat';$('.film').outerHTML=film();break
case 'zoom':size=size===2?1:2;$('.film').outerHTML=film();break
case 'ask':modal('Study assistant','<small>SCRIPTED Q&A · '+cases[sample][0]+'</small><p>Choose a question about the selected demo.</p>'+btn('why','Why this class?')+btn('map','What does the map show?')+btn('limits','Is this my anatomy?')+'<p role=status></p>');break
case 'why':case 'map':case 'limits':$('[role=status]').textContent=a==='limits'?'No. The atlas is a generic educational model. Selected study region: '+regions[region]+'.':a==='why'?cases[sample][0]+' leads at '+Math.max(...cases[sample][2])+'% in the simulated distribution. '+explanation():explanation();break
case 'report':modal('RADAR-X / Study 00'+(sample+1),'<small>SIMULATION · NO CLINICAL USE</small><p>'+(source?'Local image':'Sample film')+' · DenseNet121 awaiting training</p>'+scores()+'<p>'+explanation()+'</p>'+btn('print','Print preview'));break
case 'print':window.print();break
default:model?.control(a)
}}
window.onhashchange=render;render()

