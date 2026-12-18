const {chromium}=require('playwright-core')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+'/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-win64/chrome-headless-shell.exe',args:['--enable-gpu','--use-angle=d3d11']})
 try{
 const page=await browser.newPage({viewport:{width:1366,height:768}})
 await page.goto('http://127.0.0.1:8742/')
 await page.waitForTimeout(3000)
 console.log(await page.evaluate(()=>{let gl=document.querySelector('canvas')?.getContext('webgl2');return gl?gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL):'No hardware renderer'}))
 for(let i=0;i<5;i++){await page.waitForTimeout(1300);console.log(await page.evaluate(()=>[document.querySelector('#fps')?.textContent,document.querySelector('canvas')?.width]))}
 }finally{await browser.close()}
})()
