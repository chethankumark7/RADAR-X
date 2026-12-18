const {chromium}=require('playwright-core'),fs=require('fs'),assert=require('assert')
fs.mkdirSync('screens',{recursive:true})
;(async()=>{
let browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+'/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-win64/chrome-headless-shell.exe',args:process.env.RX_GPU?['--enable-gpu','--use-angle=d3d11']:['--enable-unsafe-swiftshader']})
try{
let p=await browser.newPage({viewport:{width:1400,height:860}})
p.setDefaultTimeout(18000)
p.on('pageerror',e=>console.log('FAIL',e))
p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,400))})
let wait=ms=>p.waitForTimeout(ms),click=s=>p.locator('[data-act="'+s+'"]').first().click(),shot=async n=>{await wait(620);await p.screenshot({path:'screens/'+n+'.jpg',quality:88,fullPage:false});console.log(n,await p.evaluate(()=>[document.body.scrollWidth,document.body.scrollHeight]))},nav=async n=>{await p.locator('nav a[href="#'+n+'"]').click();await wait(400)}
await p.goto('http://127.0.0.1:8742/')
await p.waitForSelector('#atlas');await wait(6500)
await shot('portal')
console.log('performance',await p.evaluate(()=>{let gl=document.querySelector('canvas').getContext('webgl2');return [gl?.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),document.querySelector('#fps')?.textContent]}))
await nav('scan');await p.setInputFiles('input[type=file]','public/demo.png')
await p.waitForSelector('#film')
await click('present');await p.waitForSelector('.score');await click('next');await click('skip');await click('original');await shot('scan')
console.log(await p.locator('#film img').evaluate(el=>[el.naturalWidth,el.naturalHeight]))
await click('full');await click('heat');await click('full');await click('compare');await click('invert');await click('reset')
await nav('intelligence');await shot('intelligence')
await nav('spatial');await p.waitForSelector('#markers small',{state:'attached'});await wait(900);await shot('stack')
await p.uncheck('#filmLayer');await p.check('#filmLayer');await p.uncheck('#mapLayer');await p.check('#mapLayer');await click('sp-stack');await p.selectOption('#operation','2')
let hashes=new Set();for(let i=0;i<10;i++){await p.selectOption('#material',String(i));await p.selectOption('#pattern',String(i));await wait(310);hashes.add(await p.locator('#atlas').evaluate(el=>el.toDataURL().slice(-3800)))};console.log('distinct renders',hashes.size);assert.equal(hashes.size,10)
let box=await p.locator('#atlas').boundingBox();await p.mouse.move(box.x+80,box.y+100);await p.mouse.down();await p.mouse.move(box.x+155,box.y+155,{steps:4});await p.mouse.up();await p.check('#lens');await p.locator('#atlas').hover();await click('sp-plus');await click('sp-side');await click('sp-front');await p.uncheck('#lens')
await p.selectOption('#material','6');await p.selectOption('#pattern','0');await wait(1100);await shot('lobes');let snap=p.waitForEvent('download');await click('sp-save');console.log('snapshot bytes',fs.statSync(await (await snap).path()).size)
for(let n of ['research','copilot','report','system','cases']){
await nav(n)
if(n==='research')await p.waitForSelector('.metrics')
if(n==='copilot'){await click('q1');await p.waitForSelector('#answer:not(:empty)')}
if(n==='report')for(let t of ['pdf','json']){let d=p.waitForEvent('download');await click(t);let f=await (await d).path();console.log(t,fs.statSync(f).size)}
await shot(n)
}
await click('open0');await nav('cases');await click('delete0');assert.equal(await p.locator('.case').count(),0)
await click('demo');await p.waitForSelector('.score');await nav('cases');await click('clear');assert.equal(await p.locator('.case').count(),0)
await p.setViewportSize({width:390,height:844})
await nav('portal');await shot('mobile')
await click('demo');await p.waitForSelector('.score');await shot('mobile-scan')
await nav('spatial');await shot('mobile-lab')
console.log('PASS end to end')
}finally{await browser.close()}
})()

