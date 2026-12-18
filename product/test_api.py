import urllib.request as u,json,base64,time,math,statistics
from pathlib import Path
def request(path,data=None,status=200,headers={'X-Radar':'studio'}):
    try:
        with u.urlopen(u.Request('http://127.0.0.1:8742/api/'+path,data=data,headers=headers),timeout=90) as r:
            assert r.status==status
            return json.load(r)
    except u.HTTPError as e:
        assert e.code==status,(path,e.code,e.read()[:200])
image=Path('public/demo.png').read_bytes()
request('analyze',b'bad',415)
request('analyze',image[:60],422)
request('analyze',b'bad',403,{})
request('analyze',b'bad',403,{'X-Radar':'studio','Origin':'https://example.com'})
request('models/V1',b'')
if request('health')['models']['FINAL']=='Absent':request('models/FINAL',b'',409)
assert request('health')['active']['version']=='V1'
assert request('research/V1')['metrics']['internal_test']['n_images']==371
latencies=[]
for i in range(3):
    t=time.perf_counter()
    a=request('analyze',image)
    latencies.append([a['latency'],a['total'],round((time.perf_counter()-t)*1000)])
    assert abs(sum(a['scores'])-1)<1e-6 and a['size']==[2412,1956]
    q=[x**(1/a['model']['temperature']) for x in a['raw']]
    assert max(abs(x/sum(q)-y) for x,y in zip(q,a['scores']))<1e-6
    assert a['cam'] and a['logit_delta']<.001
    assert base64.b64decode(a['pdf']).startswith(b'%PDF')
    if i:assert prev==a['cam']
    prev=a['cam']
print('PASS invalid, corrupt, origin, header, activation, fail closed, research, original size, calibration, parity, CAM repeatability, PDF')
print('prep + ONNX / through CAM / HTTP incl PDF (ms)',latencies)
print('scores',a['scores'],'box',a['box'],'delta',a['logit_delta'])

