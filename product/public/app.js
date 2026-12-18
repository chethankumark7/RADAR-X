import {lab,portal,connect,detach,spatialAction} from './spatial.js'
const $=s=>document.querySelector(s), main=$('main'),file=$('input'),pages={portal:'Portal',scan:'Scan Studio',intelligence:'Intelligence',spatial:'Spatial Lab',research:'Research',cases:'Case Library',copilot:'Copilot',report:'Report Studio',system:'System'}
const paths=['M3 12L12 3 21 12V21H15V14H9V21H3Z','M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15M4 12H20','M3 12H7L10 5 14 19 17 12H21','M12 2L22 7V17L12 22 2 17V7Z M2 7L12 12 22 7M12 12V22','M4 3V20H22M7 15L12 9 15 12 21 5','M2 6H10L12 8H22V20H2Z','M3 4H21V17H11L6 21V17H3ZM7 10H17','M5 2H15L20 7V22H5ZM9 11H16M9 15H16','M3 6H21M3 12H21M3 18H21M7 3V9M16 9V15M9 15V21']
$('nav').innerHTML=Object.entries(pages).map(([id,n],i)=>'<a href="#'+id+'"><svg viewBox="0 0 24 24"><path d="'+paths[i]+'"/></svg>'+n+'</a>').join('')
const btn=(id,t,c='')=>'<button data-act="'+id+'" class="'+c+'">'+t+'</button>',link=(p,t,c='')=>'<a class="button '+c+'" href="#'+p+'">'+t+'</a>',pct=n=>(100*n).toFixed(1)+'%',esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
let page,health,caseNow=null,historyList=[],busy=false,cam=false,compare=false,seq=false,token=0,timer,studies={},quality='Balanced'
let view
function reset(){view={zoom:1,x:0,y:0,brightness:100,contrast:100,invert:false,opacity:66}}
reset()
function note(t){clearTimeout(timer);$('#toast').textContent=t;timer=setTimeout(()=>$('#toast').textContent='',5200)}
async function api(route,body){
 const r=await fetch('/api/'+route,body!==undefined?{method:'POST',headers:{'X-Radar':'studio'},body}:{})
 if(!r.ok)throw Error((await r.json()).detail||'Request failed')
 return r.json()
}
async function status(){
 health=await api('health')
 $('#live').innerHTML=health.active?'<b>●</b> DenseNet121 &nbsp; / &nbsp; '+health.active.version+(health.active.experimental?' / EXPERIMENTAL':'')+' &nbsp; · &nbsp; CPU':'<strong>Model unavailable</strong>'
}
function go(p){if(page===p)render();else location.hash=p}
function title(n,sub=''){return '<div class="title"><div><small>'+sub+'</small><h1>'+n+'</h1></div><div class="buttons">'+(caseNow?'<small>'+(caseNow.a?.demo?'DEMO · ':'')+caseNow.w+' × '+caseNow.h+' &nbsp; '+(caseNow.a?.id.slice(0,8)||'LOCAL')+'</small>':'')+btn('pick','↑ New scan')+'</div></div>'}
function empty(){return '<section class="empty"><small>LOCAL SESSION</small><h2>No analysis selected</h2>'+link('scan','Open Scan Studio','primary')+btn('demo','Run demonstration')+'</section>'}
function summary(a){
 const s=a.summary
 return s?'Share of positive map weight by image coordinates. Left half '+pct(s.image_left)+' · right half '+pct(1-s.image_left)+' · upper half '+pct(s.upper)+' · lower half '+pct(1-s.upper)+' · central quarter '+pct(s.central)+'. These regions overlap. Image left is not a verified patient side.':'No positive Grad-CAM signal available.'
}
function scores(a){
 return '<small>'+a.model.version+' &nbsp; / &nbsp; CALIBRATED OUTPUT</small><h2>'+a.prediction+'</h2>'+(a.abstain?'<p class="warning">ABSTAIN · Low confidence. Below '+pct(a.model.threshold)+'.</p>':'')+a.scores.map((v,i)=>'<div class="score '+(v===a.confidence?'best':'')+'">'+a.model.classes[i]+'<strong>'+pct(v)+'</strong><div><i style="width:'+pct(v)+'"></i></div></div>').join('')+'<p>Top score '+pct(a.confidence)+' · T '+a.model.temperature.toFixed(4)+' · threshold '+pct(a.model.threshold)+'</p><p>Confidence describes model preference. A high score can be wrong, especially on a different source. Normal does not rule out abnormalities.</p><small>ONNX + PREP '+a.latency+' ms · WITH CAM '+a.total+' ms</small>'
}
function evidence(c,overlay=false){
 return '<div class="plate"><img alt="Original radiograph" draggable=false src="'+c.url+'">'+(overlay&&c.a?.cam?'<img class="heat" draggable=false alt="Grad-CAM" src="'+c.a.cam+'">':'')+'</div>'
}
function range(id,label,min,max,step=1){return '<label>'+label+' <output>'+view[id]+'</output><input type=range data-view="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+view[id]+'"></label>'}
function scan(c){
 if(!c)return title('Scan Studio','01 / RADIOGRAPH')+'<section id="drop" class="empty"><small>DE-IDENTIFIED FRONTAL CHEST RADIOGRAPHS</small><h2>Drop a radiograph here</h2><p>Opaque PNG or JPEG · 8-bit · 224 px minimum per side · up to 40 MP and 25 MiB. DICOM is unavailable.</p>'+btn('pick','Select image','primary')+btn('demo','Explore demonstration')+'<p>Check for identifiers burned into the image. Images stay on this computer. No permanent history.</p></section>'
 const a=c.a
 return title('Scan Studio','01 / RADIOGRAPH')+'<div class="studio"><section class="panel controls"><small>IMAGE CONTROLS</small><h3>'+c.w+' × '+c.h+'</h3><p>'+c.type+' · '+(c.bytes.size/1048576).toFixed(2)+' MiB</p>'+range('zoom','Zoom ×',.5,10,.1)+range('brightness','Brightness %',20,200)+range('contrast','Contrast %',20,220)+btn('invert',view.invert?'Undo inversion':'Invert')+btn('fit','Fit')+btn('reset','Reset')+'<p>Drag to pan. Scroll to zoom. Display changes do not affect inference.</p>'+(a?.cam?range('opacity','Map opacity %',0,100):'')+(a?'<details><summary>Model input · 224²</summary><img src="'+a.input+'" alt="Letterboxed input"><p>RGB before normalization</p></details>':'')+'</section><section class="viewer"><div class="buttons">'+btn('original','Original',!cam&&!compare?'selected':'')+(a?.cam?btn('heat','Grad-CAM',cam?'selected':'')+btn('compare','Compare',compare?'selected':''):'')+btn('full','Full screen')+'</div><div id="film" tabindex=0 aria-label="Use arrows to pan, plus or minus to zoom">'+evidence(c,cam)+(compare?evidence(c,true):'')+'</div><small>'+(compare?'ORIGINAL / GRAD-CAM':cam?'GRAD-CAM · MODEL INFLUENCE':'ORIGINAL FILE')+' · DISPLAY ONLY</small></section><section class="panel">'+(busy?'<h3 role=status>Running local analysis…</h3><progress></progress>':a?scores(a)+link('intelligence','Inspect evidence →','primary')+link('spatial','3D stack')+link('report','Report')+btn('run','Reanalyze'):'<small>INPUT CHECK</small><h2>Image decoded</h2><p>Confirm this is a de-identified frontal chest film. The model cannot verify anatomy or projection.</p>'+btn('run','Analyze image →','primary')+btn('present','Present sequence'))+'<p>'+(a?a.validation:'Server checks run on analysis.')+'</p><p>Research only. No clinical diagnosis.</p></section></div>'
}
function adjust(){
 if(!$('#film'))return
 document.querySelectorAll('.plate').forEach(p=>{
 p.querySelectorAll('img').forEach(img=>img.style.transform='translate('+view.x+'px,'+view.y+'px) scale('+view.zoom+')')
 p.firstElementChild.style.filter='brightness('+view.brightness+'%) contrast('+view.contrast+'%) invert('+Number(view.invert)+')'
 if(p.children[1])p.children[1].style.opacity=view.opacity/100
 })
}
function inspect(){
 let f=$('#film'),start
 if(!f)return
 adjust()
 f.onpointerdown=e=>{f.setPointerCapture(e.pointerId);start=[e.clientX-view.x,e.clientY-view.y]}
 f.onpointermove=e=>{if(start){view.x=e.clientX-start[0];view.y=e.clientY-start[1];adjust()}}
 f.onlostpointercapture=()=>start=null
 function zoom(delta){let r=$('[data-view=zoom]');r.value=+r.value+delta;r.dispatchEvent(new Event('input',{bubbles:true}))}
 f.onwheel=e=>{e.preventDefault();zoom(-Math.sign(e.deltaY)*.2)}
 f.onkeydown=e=>{if(e.key.startsWith('Arrow')){e.preventDefault();view.x+=e.key==='ArrowRight'?15:e.key==='ArrowLeft'?-15:0;view.y+=e.key==='ArrowDown'?15:e.key==='ArrowUp'?-15:0;adjust()}else if('+-'.includes(e.key))zoom(e.key==='+'?.2:-.2)}
}
function result(c,report){
 let a=c?.a
 if(!a)return empty()
 return title(report?'Report Studio':'Intelligence',report?'07 / PREVIEW':'02 / MODEL EVIDENCE')+'<section class="sheet"><div class="row"><h2>RADAR-X &nbsp; / &nbsp; '+a.model.version+'</h2><small>'+a.time+' · '+a.id+'</small></div><div class="result"><section><div class="pair"><figure>'+evidence(c)+'<figcaption>Original · fitted</figcaption></figure>'+(a.cam?'<figure>'+evidence(c,true)+'<figcaption>Grad-CAM · '+a.prediction+'</figcaption></figure>':'')+'</div><p>'+summary(a)+'</p><p>'+a.validation+' '+a.notice+'</p></section><section>'+scores(a)+(report?btn('pdf','Download PDF','primary')+btn('json','JSON'):link('scan','Inspect film')+link('spatial','Hologram Stack','primary')+link('report','Report')+link('copilot','Ask Copilot'))+'</section></div></section>'
}
async function load(f,demo=false){
 if(!f||busy)return
 seq=false
 if(!['image/jpeg','image/png'].includes(f.type)||f.size>26214400)return note('Select a PNG or JPEG up to 25 MiB.')
 let im=new Image(),url=URL.createObjectURL(f);im.src=url
 try{await im.decode();let w=im.naturalWidth,h=im.naturalHeight
 if(Math.min(w,h)<224||w*h>4e7||Math.max(w,h)>4*Math.min(w,h))throw Error()
 if(caseNow&&!caseNow.a)URL.revokeObjectURL(caseNow.url)
 caseNow={bytes:f,url,w,h,type:f.type};reset();cam=compare=false;go('scan')
 if(demo)await run()
 }catch{URL.revokeObjectURL(url);note('Image could not be opened or dimensions are outside limits.')}
}
async function run(){
 if(!caseNow||busy)return
 const c=caseNow;busy=true;render()
 try{
 let a=await api('analyze',c.bytes)
 caseNow={...c,a};historyList.unshift(caseNow)
 if(historyList.length>6)remove(historyList.length-1)
 cam=compare=false
 }catch(e){note(e.message);seq=false}
 finally{busy=false;render()}
}
function remove(i){
 let [c]=historyList.splice(i,1)
 if(caseNow===c)caseNow=null
 if(!historyList.some(x=>x.url===c.url)&&caseNow?.url!==c.url)URL.revokeObjectURL(c.url)
}
function library(){
 return title('Case Library','05 / TAB MEMORY')+'<p>Last six analyses in this tab. Reload to clear. Downloaded files remain on disk.</p>'+btn('demo','Run demonstration')+(historyList.length?btn('clear','Clear history'):'')+historyList.map(({a},i)=>'<section class="case"><small>'+a.time+' · '+a.model.version+' · '+a.id.slice(0,8)+'</small><h3>'+a.prediction+(a.abstain?' · Abstain':'')+'</h3><p>'+a.scores.map((v,j)=>a.model.classes[j]+' '+pct(v)).join(' / ')+'</p>'+btn('open'+i,'Reopen')+btn('report'+i,'Report')+btn('delete'+i,'Delete')+'</section>').join('')
}
function table(rows){return '<div class="scroll"><table>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</table></div>'}
async function study(v){
 if(!studies[v])studies[v]=await api('research/'+v)
 return studies[v]
}
async function research(){
 let html=title('Research Laboratory','04 / HISTORICAL EVALUATION')+'<p>These are historical results. No new held-out test was run here. Comparison requires two verified packages.</p>'
 for(let v of ['V1','FINAL']){
 if(!['Active','Check and activate'].includes(health.models[v]))continue
 try{
 let d=await study(v),m=d.metrics,i=m.internal_test,e=m.external_test_covidgr,t=d.training
 html+='<section class="sheet"><small>RADAR-X / '+v+'</small><div class="metrics">'+[['Validation F1',m.validation.macro_f1],['Internal F1',i.macro_f1],['Internal ROC AUC',i.macro_roc_auc_ovr],['External binary AUC',e.two_class_roc_auc]].map(([k,x])=>'<div>'+k+'<h2>'+x.toFixed(4)+'</h2></div>').join('')+'</div><h3>Domain shift · COVIDGR</h3><p>'+e.other_pneumonia_drift_count+' of '+e.n_images+' external films were assigned Other Pneumonia although that class was absent. Cropped PA images, missing patient IDs and different source distributions limit comparisons. Binary AUC and internal three-class AUC measure different tasks.</p><p>Internal ECE '+i.ece_uncalibrated.toFixed(4)+' → '+i.ece_calibrated.toFixed(4)+' · External ECE after calibration '+e.ece_calibrated_3cls.toFixed(4)+'</p>'+table([['Split','Normal','COVID-19','Other','Images','Groups'],...d.splits.map(x=>x.split('|').slice(1,-1))])+'<p>'+esc(t.optimizer)+' · seed '+t.seed+' · batch '+t.batch_size+' · head epochs '+t.head_epochs+'</p><div class="plots">'+d.plots.map(n=>'<a target=_blank rel=noopener href="/api/plot/'+v+'/'+n+'"><img loading=lazy src="/api/plot/'+v+'/'+n+'" alt="'+n+'">'+n.replaceAll('_',' ')+' ↗</a>').join('')+'</div><h3>Internal performance by source</h3>'+table([['Source','Images','Accuracy'],...d.bias.per_source_internal_test.map(s=>[s.source_dataset,s.n_images,pct(s.accuracy)])])+'<details><summary>Training history</summary>'+table([Object.keys(d.history[0]),...d.history.map(Object.values)])+'</details><details><summary>Reported metrics and separate audit replay</summary><p>Replay predictions differ from the original evaluation. Original per-image logits are missing. The cause is unresolved.</p><pre>'+esc(JSON.stringify({reported:m,auditReplay:d.replay},null,2))+'</pre></details></section>'
 }catch{html+='<p>'+v+' research schema or verified evidence unavailable.</p>'}
 }
 return html
}
const questions=['What does this prediction mean?','Why is the model uncertain?','What does the heatmap show?','What is DenseNet121?','How was it trained?','How reliable is external evaluation?']
async function answer(q){
 let a=caseNow?.a,v=a?.model.version||health.active?.version
 if(/treat|diagnos|medication|prescri/i.test(q))return 'This tool cannot diagnose or recommend treatment.'
 if(/heat|attention|locali|grad|pathology/i.test(q))return 'Grad-CAM weights final feature maps by gradients of the top logit. It cannot confirm pathology, location or boundaries. '+(a?summary(a):'')
 if(/train|external|reliable|dataset/i.test(q)){
 let d=await study(v),e=d.metrics.external_test_covidgr
 return v+' used '+d.training.optimizer+' with batch size '+d.training.batch_size+'. Historical internal macro F1 was '+d.metrics.internal_test.macro_f1.toFixed(4)+'. External COVIDGR binary AUC was '+e.two_class_roc_auc.toFixed(4)+'. '+e.other_pneumonia_drift_count+' of '+e.n_images+' predictions fell outside the two external labels. Do not generalize to clinical settings.'
 }
 if(/dense|network|architecture/i.test(q))return 'DenseNet121 is a convolutional classifier. Each dense block reuses earlier features. The final head returns three logits. Temperature scaling changes their distribution.'
 if(!a)return 'Analyze a film first or select a model question.'
 if(!/uncert|confiden|predict|mean|result|score|class/i.test(q))return 'I can explain the listed topics only.'
 return a.model.version+' · '+a.model.classes.map((c,i)=>c+' '+pct(a.scores[i])).join(', ')+'. '+(a.abstain?'Abstain. The top score is below ':'The top score meets the threshold of ')+pct(a.model.threshold)+'. The distribution describes competing labels. The model cannot identify the cause of uncertainty or exclude other disease.'
}
function copilot(){return title('Copilot','06 / LOCAL RULE-BASED EXPLANATIONS')+'<div class="sheet"><h2>Ask about the evidence</h2><p>Structured responses only. No language model or external service.</p>'+questions.map((q,i)=>btn('q'+i,q)).join('')+'<form><input required maxlength=200 aria-label="Question" placeholder="Ask about the current prediction"><button class=primary>Ask</button></form><p id=answer role=status></p></div>'}
function system(){return title('System','08 / LOCAL ENGINE')+'<section class="sheet"><h2>Model registry</h2>'+Object.entries(health.models).map(([v,s])=>'<div class="case">'+v+(v==='FINAL'?' (experimental)':'')+' · '+s+(s==='Absent'||s.includes('manifest')?'':btn('activate'+v,'Verify & activate'))+'</div>').join('')+'<p>One CPU worker. Activation verifies the local package and runs a parity probe. Previous cases retain their release identity.</p><pre>'+esc(JSON.stringify(health.active,null,2))+'</pre></section>'}
function download(data,name){let u=URL.createObjectURL(data),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),3000)}
async function render(){
 let id=++token;detach();page=location.hash.slice(1)||'portal'
 if(!Object.hasOwn(pages,page))page='portal'
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+page))
 let c=caseNow
 main.innerHTML=({portal,scan:()=>scan(c),intelligence:()=>result(c),spatial:()=>lab(c),cases:library,report:()=>result(c,true),copilot,system,research:()=>'<progress></progress>'})[page]()
 if(page==='research'){let html=await research();if(id===token)main.innerHTML=html;return}
 if($('#atlas'))connect(c,page,quality)
 inspect()
 if(seq&&page==='scan'){
 main.insertAdjacentHTML('afterbegin','<div class="sequence">From Radiograph to Spatial Intelligence · '+(busy?'Validating and running inference':cam?'Model attention · '+summary(c.a):'Validation complete · '+c.a.validation)+' '+(!busy?btn('next',cam||!c.a?.cam?'Explore generic anatomy':'Reveal Grad-CAM'):'')+btn('skip','Skip')+'</div>')
 }
 if($('form'))$('form').onsubmit=e=>{e.preventDefault();ask($('form input').value)}
}
async function ask(q){let el=$('#answer');el.textContent=await answer(q).catch(()=>'Verified metrics unavailable.')}
document.oninput=e=>{
 let n=e.target.dataset.view
 if(n){view[n]=+e.target.value;e.target.previousElementSibling.value=e.target.value;adjust()}
}
document.onclick=async e=>{
 let b=e.target.closest('[data-act]'),k=b?.dataset.act
 if(!k)return
 let a=caseNow?.a
 try{
 if(k.startsWith('sp-')){spatialAction(k.slice(3));return}
 if(busy&&!['skip','full'].includes(k))return note('Wait for the active analysis.')
 if(k.startsWith('activate')){health=await api('models/'+k.slice(8),'');await status();return render()}
 if(/^q\d/.test(k))return ask(questions[+k[1]])
 if(/^(open|report|delete)\d/.test(k)){
 let i=+k.at(-1)
 if(k.startsWith('delete')){remove(i);return render()}
 caseNow=historyList[i];reset();cam=compare=false;return go(k.startsWith('open')?'scan':'report')
 }
 switch(k){
 case 'clear':while(historyList.length)remove(0);break
 case 'pick':file.click();return
 case 'demo':return await load(await (await fetch('/demo.png')).blob(),true)
 case 'present':seq=true;return run()
 case 'skip':seq=false;break
 case 'next':if(cam){seq=false;return go('spatial')}if(!a?.cam){seq=false;return go('spatial')}cam=true;break
 case 'run':return run()
 case 'fit':view.x=view.y=0;view.zoom=1;break
 case 'reset':reset();break
 case 'invert':view.invert=!view.invert;break
 case 'original':case 'heat':case 'compare':cam=k==='heat';compare=k==='compare';if(document.fullscreenElement){$('.viewer').querySelector('#film').innerHTML=evidence(caseNow,cam)+(compare?evidence(caseNow,true):'');$('.viewer small').textContent=k;document.querySelectorAll('.viewer button').forEach(x=>x.classList.toggle('selected',x===b));adjust();return}break
 case 'full':return document.fullscreenElement?document.exitFullscreen():$('.viewer').requestFullscreen()
 case 'pdf':return download(new Blob([Uint8Array.from(atob(a.pdf),x=>x.charCodeAt(0))],{type:'application/pdf'}),a.id+'.pdf')
 case 'json':{let {pdf,...data}=a;return download(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),a.id+'.json')}
 }
 render()
 }catch(err){note(err.message)}
}
file.onchange=()=>{load(file.files[0]);file.value=''}
document.ondragover=e=>e.preventDefault()
document.ondrop=e=>{e.preventDefault();load(e.dataTransfer.files[0])}
window.onhashchange=()=>{seq=false;render();scrollTo(0,0)}
await status();render()
