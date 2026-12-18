from pathlib import Path
import base64, hashlib, io, json, time, uuid, datetime
import torch
from torch import nn
from torchvision.models import densenet121
import numpy as np
import onnx, onnxruntime as ort
from PIL import Image, ImageOps

BASE=Path(__file__).resolve().parent
ROOT=BASE.parent/'artifacts'
CLASSES=['Normal','COVID-19','Other Pneumonia']
STEM='models/radarx_densenet121'
torch.set_num_threads(3)
Image.MAX_IMAGE_PIXELS=40000000
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def check(ok,reason):
    if not ok: raise ValueError(reason)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def directory(v):
    check(v in ('V1','FINAL'),'Unknown release')
    return ROOT/('RADAR-X-'+v)
def verify(v):
    d=directory(v)
    pins=read(BASE/(v+'.json'))
    required=[STEM+'.pth',STEM+'.onnx']+['config/'+x+'.json' for x in ('model_config','preprocessing_config','calibration_config','class_mapping')]
    check(set(required)<=pins.keys(),'Incomplete trust manifest')
    for name,h in pins.items():
        f=(d/name).resolve()
        check(f.is_relative_to(d.resolve()) and digest(f)==h,'Artifact integrity failure')
    return pins
def decode(data):
    with Image.open(io.BytesIO(data),formats=['PNG','JPEG']) as im:
        w,h=im.size
        check(getattr(im,'n_frames',1)==1 and min(w,h)>=224 and w*h<=40000000 and max(w,h)<=4*min(w,h),'Invalid dimensions')
        check(im.mode in ('L','RGB','RGBA') and ('A' not in im.mode or im.getextrema()[3]==(255,255)) and 'transparency' not in im.info,'Use opaque 8-bit grayscale or RGB')
        if im.format=='PNG':
            check(data[24]==8,'8-bit PNG required')
            with Image.open(io.BytesIO(data)) as raw: raw.verify()
    with Image.open(io.BytesIO(data)) as im:
        rgb=ImageOps.exif_transpose(im).convert('RGB')
        check(any(a!=b for a,b in rgb.getextrema()),'Flat image')
        return rgb
def png(im):
    out=io.BytesIO()
    im.save(out,'PNG')
    return 'data:image/png;base64,'+base64.b64encode(out.getvalue()).decode()
def softmax(x):
    p=np.exp(x-x.max())
    p=p/p.sum()
    check(np.isfinite(p).all() and abs(p.sum()-1)<1e-6,'Invalid distribution')
    return p

class Model:
    def __init__(self,v):
        d=directory(v)
        hashes=verify(v)
        cfg=lambda n:read(d/'config'/(n+'.json'))
        m,pre,cal=map(cfg,['model_config','preprocessing_config','calibration_config'])
        mapping=cfg('class_mapping')
        check(mapping['canonical_classes']=={str(i):c for i,c in enumerate(CLASSES)} and mapping['name_to_index']==dict(zip(CLASSES,range(3))),'Class order')
        if v=='FINAL' and 'checkpoint_sha256' not in m:
            check('RELEASE_MANIFEST.json' in hashes,'Missing pinned release manifest')
            release=read(d/'RELEASE_MANIFEST.json')
            check(release['mission']=='RX-FINAL-001' and all(hashes.get(r['path'])==r['sha256'] for r in release['files']),'Release inventory mismatch')
            m['checkpoint_sha256']=next(r['sha256'] for r in release['files'] if r['path']==STEM+'.pth')
        check(m['architecture'].lower()=='densenet121' and m['num_classes']==3 and m['checkpoint_sha256']==hashes[STEM+'.pth'],'Architecture or weights')
        check(pre['input_shape']==[3,224,224] and pre['color_mode']=='RGB' and pre['resize_strategy']=='aspect_preserving_letterbox_pad_bilinear','Preprocessing')
        self.mean,self.std=[np.array(pre[k],dtype='float32') for k in ['mean','std']]
        check(self.mean.shape==self.std.shape==(3,) and np.isfinite(self.mean+self.std).all() and (self.std>0).all(),'Normalization')
        self.T,self.limit=cal['temperature'],cal['low_confidence_threshold']
        check(0<self.T<1e4 and 0<self.limit<1 and 'temperature' in cal['method'],'Calibration')
        path=d/(STEM+'.onnx')
        graph=onnx.load(str(path),load_external_data=False)
        for t in graph.graph.initializer:
            if t.external_data:
                loc=dict((e.key,e.value) for e in t.external_data)['location']
                check(loc==path.name+'.data' and 'models/'+loc in hashes,'External weights')
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=3
        self.session=ort.InferenceSession(str(path),opts,providers=['CPUExecutionProvider'])
        inp,=self.session.get_inputs()
        out,=self.session.get_outputs()
        check(inp.type==out.type=='tensor(float)' and inp.shape[1:]==[3,224,224] and out.shape[1:]==[3],'Graph signature')
        self.name=inp.name
        with torch.serialization.safe_globals([torch.torch_version.TorchVersion]):
            weights=torch.load(d/(STEM+'.pth'),map_location='cpu',weights_only=True)
        for key in ['state_dict','model_state_dict','model']:
            if key in weights:
                weights=weights[key]
                break
        net=densenet121(weights=None)
        head=nn.Linear(1024,3)
        if 'classifier.1.weight' in weights:
            rate=m.get('config',{}).get('classifier_dropout',m.get('dropout',m.get('training_config',{}).get('dropout')))
            check(rate is not None and 0<=rate<1,'Missing or invalid dropout')
            head=nn.Sequential(nn.Dropout(float(rate)),head)
        net.classifier=head
        net.load_state_dict(weights,strict=True)
        self.net=net.eval().requires_grad_(False)
        self.info=dict(version=v,experimental=v=='FINAL',external_sha256=hashes.get(STEM+'.onnx.data'),parameters=sum(p.numel() for p in net.parameters()),architecture=m['architecture'],head=str(head),classes=CLASSES,temperature=self.T,threshold=self.limit,checkpoint=hashes[STEM+'.pth'],onnx=hashes[STEM+'.onnx'],preprocessing=pre,provider=self.session.get_providers()[0])
        probe=self.analyze(decode((BASE/'public/demo.png').read_bytes()))
        check(probe['cam'] is not None,'Grad-CAM probe failed')
        self.info['probe_delta']=probe['logit_delta']
    def prepare(self,im):
        ratio=224/max(im.size)
        w,h=[max(1,round(i*ratio)) for i in im.size]
        x,y=(224-w)//2,(224-h)//2
        tile=Image.new('RGB',(224,224))
        tile.paste(im.resize((w,h),Image.Resampling.BILINEAR),(x,y))
        arr=(np.asarray(tile,np.float32)/255-self.mean)/self.std
        return tile,np.ascontiguousarray(arr.transpose(2,0,1)[None]),(x,y,x+w,y+h)
    def analyze(self,im):
        t=time.perf_counter()
        tile,x,box=self.prepare(im)
        logits=self.session.run(None,{self.name:x})[0]
        check(logits.shape==(1,3) and np.isfinite(logits).all(),'Invalid logits')
        logits=logits[0].astype(float)
        p=softmax(logits/self.T)
        i=int(p.argmax())
        latency=(time.perf_counter()-t)*1000
        a=self.net.features(torch.from_numpy(x)).relu().detach().requires_grad_()
        y=self.net.classifier(a.mean((2,3)))
        delta=float(np.abs(y.detach().numpy()[0]-logits).max())
        check(delta<1e-3,'Runtime mismatch')
        grad=torch.autograd.grad(y[0,i],a)[0]
        heat=(grad.mean((2,3),keepdim=True)*a.detach()).sum(1).relu()[0].numpy()
        heat=(heat-heat.min())/(np.ptp(heat)+1e-8)
        crop=Image.fromarray((heat*255).astype('uint8')).resize((224,224),Image.Resampling.BILINEAR).crop(box)
        z=np.array(crop,dtype=float)
        summary=cam=None
        if z.sum()>0:
            h,w=z.shape
            summary=dict(image_left=z[:,:w//2].sum()/z.sum(),upper=z[:h//2].sum()/z.sum(),central=z[h//4:3*h//4,w//4:3*w//4].sum()/z.sum())
            q=z/255
            cam=png(Image.fromarray(np.stack([np.clip(q*2,0,1),np.sin(q*np.pi),1-q,np.sqrt(q)],2).__mul__(255).astype('uint8')))
        return dict(id=uuid.uuid4().hex,time=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),model=self.info,
            logits=logits.tolist(),torch_logits=y.detach()[0].tolist(),
            tensor_sha256=hashlib.sha256(x.tobytes()).hexdigest(),activation_shape=list(a.shape),gradient_shape=list(grad.shape),
            size=im.size,box=box,input=png(tile),cam=cam,summary=summary,logit_delta=delta,raw=softmax(logits).tolist(),scores=p.tolist(),
            prediction=CLASSES[i],confidence=float(p[i]),abstain=bool(p[i]<self.limit),latency=round(latency,1),total=round((time.perf_counter()-t)*1000,1),
            notice='Research and education only. No clinical diagnosis. Confidence can be wrong under dataset shift. Grad-CAM shows influence, not lesion boundaries. No validated localization.')



