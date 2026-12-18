import asyncio, os, traceback, re, csv, secrets
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from typing import Literal
from reportlab import rl_config
rl_config.useA85=0
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from engine import *

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
lock=asyncio.Lock()
active=None
failures={}
def activate(v):
    global active
    try:
        candidate=Model(v)
    except Exception as e:
        if directory(v).is_dir(): failures[v]=type(e).__name__+' during verification'
        if os.getenv('RX_DEBUG') and directory(v).is_dir(): traceback.print_exc()
        return False
    failures.pop(v,None)
    active=candidate
    return True
activate(os.getenv('RX_MODEL','V1'))

@app.middleware('http')
async def local(req,call):
    host=req.headers.get('host','')
    from starlette.responses import JSONResponse
    if host not in ('localhost:8742','127.0.0.1:8742') or req.headers.get('origin','http://'+host)!='http://'+host or req.headers.get('sec-fetch-site')=='cross-site' or (req.method=='POST' and req.headers.get('x-radar')!='studio'):
        return JSONResponse({'detail':'Local workstation only'},403)
    res=await call(req)
    res.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"})
    return res

Version=Literal['V1','FINAL']
@app.get('/api/health')
def health():
    return dict(active=active.info if active else None,models={v:failures.get(v) or ('Active' if active and active.info['version']==v else 'Absent' if not directory(v).is_dir() else 'Requires trusted manifest' if not (BASE/(v+'.json')).is_file() else 'Check and activate') for v in ('V1','FINAL')},busy=lock.locked())

@app.post('/api/models/{v}')
async def switch(v:Version):
    if lock.locked(): raise HTTPException(429,'Engine busy')
    async with lock:
        if not await run_in_threadpool(activate,v):raise HTTPException(409,'Verification failed. Previous engine retained.')
        return health()

def pdf(a,im):
    buf=io.BytesIO()
    c=canvas.Canvas(buf,pagesize=(595,842))
    c.setTitle('RADAR-X | Research analysis')
    def line(x,y,t,size=11,bold=False):
        c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        c.drawString(x,y,t)
    c.setFillColorRGB(.02,.11,.17);c.rect(0,742,595,100,fill=1)
    c.setFillColorRGB(.44,.96,.87);line(32,798,'RADAR-X     /     Spatial Medical Intelligence',18,True)
    line(32,765,'RESEARCH ONLY    |    '+a['model']['version']+'    |    '+a['time']+('   DEMO' if a['demo'] else ''))
    c.setFillColorRGB(.04,.15,.21)
    line(32,715,'Analysis   '+a['id'])
    small=im.copy();small.thumbnail((810,810))
    line(32,680,'Original image • fitted',11,True);line(307,680,'Grad-CAM • model influence',11,True)
    for x in (32,307):
        if x==307:
            if not a['cam']:
                line(x,550,'No positive attention');continue
            overlay=Image.open(io.BytesIO(base64.b64decode(a['cam'].split(',')[1]))).resize(small.size)
            small=Image.blend(small,Image.alpha_composite(small.convert('RGBA'),overlay).convert('RGB'),.65)
        c.drawImage(ImageReader(small),x,420,252,248,preserveAspectRatio=True)
    line(32,381,a['prediction']+'   /   '+('ABSTAIN • low confidence' if a['abstain'] else 'Top model score'),17,True)
    for i,(label,s) in enumerate(zip(CLASSES,a['scores'])):
        y=342-i*31
        line(32,y,label);line(171,y,f'{s:.2%}',11,True)
        c.rect(230,y,300*s,7,fill=1)
    line(32,242,'Temperature %.5f     |     Threshold %.1f%%     |     Input 224 x 224     |     ONNX %.1f ms'%(a['model']['temperature'],100*a['model']['threshold'],a['latency']))
    line(32,201,'Interpretation limits',13,True)
    for i,s in enumerate(['Confidence is a model score. It does not measure clinical correctness.','External performance can decrease with scanner, source and case mix.','Grad-CAM is experimental. It does not locate lesions or establish severity.','File validation does not confirm anatomy, projection or image quality.','Do not use this output for diagnosis or treatment.']):
        line(32,176-i*19,s)
    line(32,44,'SHA-256   '+a['model']['checkpoint'],9)
    c.save()
    return base64.b64encode(buf.getvalue()).decode()

def analyze(data):
    try: im=decode(data)
    except Exception:raise HTTPException(422,'Invalid image. Use a non-flat opaque PNG or JPEG, at least 224 px per side, at most 40 MP and 4:1.')
    try:
        a=active.analyze(im)
        a['demo']=hashlib.sha256(data).hexdigest()==digest(BASE/'public/demo.png')
        a['validation']='Decoded, size and pixel range checked. Anatomy and orientation unverified.'
        a['pdf']=pdf(a,im)
        return a
    except Exception:
        if os.getenv('RX_DEBUG'):traceback.print_exc()
        raise HTTPException(503,'Analysis failed. No result released.')

@app.post('/api/analyze')
async def run(req:Request):
    if active is None: raise HTTPException(503,'No verified model')
    if lock.locked():raise HTTPException(429,'Engine busy')
    async with lock:
        if int(req.headers.get('content-length','0'))>26214400:raise HTTPException(413,'25 MiB maximum')
        data=bytearray()
        async for chunk in req.stream():
            if len(data)+len(chunk)>26214400: raise HTTPException(413,'25 MiB maximum')
            data.extend(chunk)
        if not data.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff')):raise HTTPException(415,'PNG or JPEG required')
        return await run_in_threadpool(analyze,bytes(data))

@app.get('/api/research/{v}')
def research(v:Version):
    try:
        pins=verify(v)
        d=directory(v)
        load=lambda name:read(d/'reports'/(name+'.json')) if 'reports/'+name+'.json' in pins else {}
        hand=(d/'ARIA_HANDOVER.md').read_text(encoding='utf8') if 'ARIA_HANDOVER.md' in pins else ''
        return dict(metrics=load('evaluation_metrics'),bias=load('source_bias_report'),training=read(d/'config/model_config.json').get('training_config',{}),
          history=list(csv.DictReader((d/'reports/training_history.csv').read_text(encoding='utf-8-sig').splitlines())) if 'reports/training_history.csv' in pins else [],
          splits=[s for s in hand.splitlines() if re.match(r'^\|(Train|Validation|Internal test|External test) *\|',s)][:4],
          replay=read(d/'ARIA_HANDOVER.json')['verification'].get('replay') if v=='V1' else None,
          plots=[Path(n).stem for n in pins if n.startswith('visualizations/') and n.endswith('.png') and 'sample_grid' not in n])
    except Exception:raise HTTPException(404,'Verified research package unavailable')

@app.get('/api/plot/{v}/{name}')
def plot(v:Version,name:str):
    n='visualizations/'+name+'.png'
    if re.fullmatch('[a-z0-9_]+',name) and (BASE/(v+'.json')).exists() and n in read(BASE/(v+'.json')) and digest(directory(v)/n)==read(BASE/(v+'.json'))[n]:
        return FileResponse(directory(v)/n)
    raise HTTPException(404)
app.mount('/',StaticFiles(directory=BASE/'public',html=True))

