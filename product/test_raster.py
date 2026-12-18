from PIL import Image,ImageOps
import json,io,urllib.request as u,urllib.error
def submit(im,fmt,status):
    stream=io.BytesIO()
    im.save(stream,fmt)
    req=u.Request('http://127.0.0.1:8742/api/analyze',stream.getvalue(),{'X-Radar':'studio'})
    try:
        with u.urlopen(req) as res:
            assert res.status==status
            a=json.load(res)
            assert tuple(a['size'])==im.size and a['cam']
    except urllib.error.HTTPError as err:
        assert err.code==status
with Image.open('public/demo.png') as im:
    submit(im.convert('L').resize((720,584)),'JPEG',200)
    submit(im.resize((120,140)),'PNG',422)
submit(Image.new('L',(300,300)),'PNG',422)
submit(Image.new('RGBA',(300,300)),'PNG',422)
print('PASS JPEG + Grad-CAM, undersize, flat, transparent raster checks')
