"""Exercise candidate verification without writing to the release directory."""
import engine as e
import tempfile,shutil,json,os
from pathlib import Path
os.environ['RX_MODEL']='V1'
import server
assert server.active
v1=server.active
with tempfile.TemporaryDirectory(dir=e.BASE) as name:
    root=Path(name)
    original=e.directory('V1')
    pins=e.read(e.BASE/'V1.json')
    e.ROOT=root
    e.BASE=root
    dst=root/'RADAR-X-FINAL'
    for n in list(pins):
        if n.startswith(('config/','models/')):
            (dst/n).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(original/n,dst/n)
        else: del pins[n]
    (root/'public').mkdir()
    shutil.copyfile(Path(__file__).parent/'public/demo.png',root/'public/demo.png')
    ck=e.STEM+'.pth'
    with e.torch.serialization.safe_globals([e.torch.torch_version.TorchVersion]):
        weights=e.torch.load(dst/ck,map_location='cpu',weights_only=True)
    for k in ['state_dict','model_state_dict','model']:
        if k in weights:
            weights=weights[k]
            break
    state={k.replace('classifier.','classifier.1.'):w for k,w in weights.items()}
    e.torch.save(state,dst/ck)
    pins[ck]=e.digest(dst/ck)
    n='config/model_config.json'
    cfg=e.read(dst/n)
    cfg.update(checkpoint_sha256=pins[ck],dropout=.25)
    (dst/n).write_text(json.dumps(cfg))
    pins[n]=e.digest(dst/n)
    (root/'FINAL.json').write_text(json.dumps(pins))
    assert server.activate('FINAL') and 'Dropout' in server.active.info['head']
    print('PASS isolated V1-equivalent Dropout + Linear candidate, probe parity',server.active.info['probe_delta'])
    held=server.active
    (dst/n).write_text('{}')
    assert not server.activate('FINAL') and server.active is held
    print('PASS modified config rejected; previous engine retained')
    im=e.decode((root/'public/demo.png').read_bytes())
    before=v1.analyze(im)
    x=v1.prepare(im)[1]
    assert e.np.array_equal(x,v1.prepare(im)[1])
    with e.torch.no_grad():
        a=v1.net.features(e.torch.from_numpy(x)).relu()
        j=int(e.np.argmax(before['scores']))
        w=v1.net.classifier.weight[j]
        def hot(weights):
            z=(a*weights[None,:,None,None]).sum(1).relu()
            return z/(z.max()+1e-8)
        e.torch.manual_seed(72)
        delta=(hot(w)-hot(e.torch.randn_like(w))).abs().mean().item()
        assert delta>1e-4
        print('PASS deterministic tensor and classifier-weight sensitivity on demo, mean normalized change',delta)

