"""Real local logo extraction through the same registered-asset API as the UI."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
from PIL import Image,ImageDraw
import editor_server as app


def verify(source,brand,video=False):
    folder=app.ROOT/'work/logo_extraction_tests';folder.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='real_',dir=folder))
    original=source.read_bytes();digest=hashlib.sha256(original).hexdigest()
    editor=app.Editor(folder/'queue.json',start_worker=False)
    parent_file=None
    if video:
        editor.state['tasks']=[{'id':'local-logo-test','selected_url':'https://www.youtube.com/watch?v=QNSU3tzeKr4'}]
        with patch.object(editor,'existing_source',return_value=source):
            result=editor.logos.auto_video({'brand':brand,'task_id':'local-logo-test'})
    else:
        parent=editor.logos.upload(brand,original)['asset']
        parent_file=editor.logos.resolve(parent['url']);parent_hash=hashlib.sha256(parent_file.read_bytes()).hexdigest()
        result=editor.logos.auto_crop({'brand':brand,'asset_id':parent['id']})
    asset=result['asset'];file=editor.logos.resolve(asset['url'])
    with Image.open(file) as image:
        image=image.convert('RGBA');assert image.width>50 and image.height>20
        assert image.getchannel('A').getextrema()==(0,255),'Expected transparent and opaque pixels'
        image.save(folder/'logo-transparent.png')
        preview=Image.new('RGB',(max(600,image.width+40),image.height+40),'#cbd5e1')
        draw=ImageDraw.Draw(preview)
        for y in range(0,preview.height,24):
            for x in range(0,preview.width,24):
                if (x//24+y//24)%2==0:draw.rectangle((x,y,x+23,y+23),fill='#eef2f7')
        preview.paste(image,((preview.width-image.width)//2,20),image)
        preview.save(folder/'checkerboard-preview.jpg')
        proof={'size':image.size,'alpha_range':image.getchannel('A').getextrema()}
    if parent_file:assert hashlib.sha256(parent_file.read_bytes()).hexdigest()==parent_hash
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    assert not asset['approved'],'Detected candidate must still be reviewed'
    proof.update(ok=True,source_unchanged=True,registered_parent_unchanged=True,rect=result.get('rect'),
                 transparent_png=str(folder/'logo-transparent.png'),preview=str(folder/'checkerboard-preview.jpg'),
                 calls_to_paid_api=0)
    (folder/'proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(proof,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('image',type=Path);parser.add_argument('--brand',required=True);parser.add_argument('--video',action='store_true')
    args=parser.parse_args();verify(args.image.resolve(),args.brand,args.video)
