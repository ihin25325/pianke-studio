"""Local brand-text locator and flat-background logo matte; no cloud calls."""
from pathlib import Path
import json
import math
import re
import sys
from PIL import Image, ImageStat


def normalized(value):
    return re.sub(r'[^a-z0-9\u3400-\u9fff]', '', str(value).casefold())


def locate(image, brand, rows):
    terms={normalized(brand), *[normalized(v) for v in re.findall(r'[a-zA-Z0-9]+|[\u3400-\u9fff]+',brand)]}
    terms={v for v in terms if len(v)>=3}
    if not terms:raise ValueError('品牌名至少包含三个字母或汉字；短名称请手动框选。')
    boxes=[]
    for polygon,text,confidence in rows or []:
        if confidence<.65:continue
        xs=[float(p[0]) for p in polygon];ys=[float(p[1]) for p in polygon]
        if not all(math.isfinite(v) for v in xs+ys):continue
        boxes.append((min(xs),min(ys),max(xs),max(ys),normalized(text),float(confidence)))
    def matches_brand(text):
        if text in terms:return True
        for term in terms:
            if term in text and len(text)<=len(term)+2:return True
            # Chinese/English bilingual marks are often recognized as one OCR box.
            remaining=text.replace(term,'',1) if term in text else ''
            if term in text and re.fullmatch(r'[\u3400-\u9fff]{1,8}',remaining):return True
        return False
    matches=[b for b in boxes if matches_brand(b[4])]
    if not matches:raise ValueError('未识别到与品牌名匹配的清晰字标，请换一帧或手动框选。')
    # Prefer a large, clear wordmark, rather than tiny text printed on the product.
    best=max(matches,key=lambda b:(b[2]-b[0])*(b[3]-b[1])*b[5])
    x0,y0,x1,y1=best[:4];height=y1-y0
    for box in boxes:
        if abs((box[1]+box[3]-y0-y1)/2)<height*.4 and box[3]-box[1]>height*.5 and min(abs(box[0]-x1),abs(x0-box[2]))<height*.7:
            x0=min(x0,box[0]);y0=min(y0,box[1]);x1=max(x1,box[2]);y1=max(y1,box[3])
    pad=max(8,round(height*.08))
    rect=[max(0,int(x0-pad)),max(0,int(y0-pad)),min(image.width,int(x1+pad)),min(image.height,int(y1+pad))]
    if rect[2]-rect[0]<50 or rect[3]-rect[1]<20:raise ValueError('字标像素太小，请使用更清晰的画面或官网原图。')
    return rect


def matte(image):
    """Unmatte near-white/black flat backgrounds, keeping soft antialias edges."""
    im=image.convert('RGBA');rgb=im.convert('RGB');w,h=im.size
    patches=[rgb.crop((x,y,x+min(5,w),y+min(5,h))) for x,y in [(0,0),(max(0,w-5),0),(0,max(0,h-5)),(max(0,w-5),max(0,h-5))]]
    means=[ImageStat.Stat(p).mean for p in patches]
    light=all(min(v)>225 and max(v)-min(v)<20 for v in means)
    dark=all(max(v)<30 for v in means)
    if not (light or dark):raise ValueError('背景不是干净的白底或黑底。请缩小框选范围，或上传透明 Logo。')
    bg=255 if light else 0
    output=[];solid=0;transparent=0
    pixels=im.get_flattened_data() if hasattr(im,'get_flattened_data') else im.getdata()
    for r,g,b,a in pixels:
        distance=max(abs(r-bg),abs(g-bg),abs(b-bg))
        alpha=0 if distance<=12 else min(255,round((distance-12)*255/243))
        alpha=min(a,alpha)
        if alpha==0:output.append((0,0,0,0));transparent+=1;continue
        fraction=max(distance/255,1/255)
        color=tuple(max(0,min(255,round((c-bg*(1-fraction))/fraction))) for c in (r,g,b))
        output.append((*color,alpha));solid+=alpha>220
    if transparent<w*h*.05 or solid<20:raise ValueError('提取结果不可靠，请手动框选。')
    result=Image.new('RGBA',im.size);result.putdata(output)
    box=result.getchannel('A').getbbox()
    if not box:raise ValueError('没有提取到可见 Logo。')
    return result.crop(box)


def ocr_engine():
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'tools/vision_packages'))
    try:
        import cv2
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:raise ValueError('请先安装本地视觉组件，或使用手动框选去底。') from None
    engine=RapidOCR()
    return lambda image: engine(cv2.cvtColor(np.array(image.convert('RGB')),cv2.COLOR_RGB2BGR),use_cls=False)[0]


def detect(file,brand):
    engine=ocr_engine()
    with Image.open(file) as source:
        image=source.convert('RGB');image.thumbnail((2000,1600))
    rect=locate(image,brand,engine(image))
    matte(image.crop(rect)) # Refuse photographic/complex backgrounds before offering a candidate.
    return [rect[0]/image.width,rect[1]/image.height,(rect[2]-rect[0])/image.width,(rect[3]-rect[1])/image.height]


def crop_wordmark(image,brand,rows,whole_asset=False):
    """Verify text identity, retain nearby graphic marks, reject complex backdrops."""
    rect=locate(image,brand,rows)
    if whole_asset:
        alpha=image.convert('RGBA').getchannel('A')
        if alpha.getextrema()[0]<240:
            box=alpha.getbbox()
            if box:return image.convert('RGBA').crop(box)
        # An official standalone logo can contain icons and a tagline outside OCR.
        try:return matte(image)
        except ValueError:pass
    x0,y0,x1,y1=rect;h=y1-y0
    expanded=(max(0,round(x0-1.8*h)),max(0,round(y0-.6*h)),min(image.width,round(x1+.3*h)),min(image.height,round(y1+.8*h)))
    try:return matte(image.crop(expanded))
    except ValueError:return matte(image.crop(rect))


def checked_asset(file,brand):
    import io,base64
    with Image.open(file) as original:
        image=original.convert('RGBA');image.thumbnail((2000,1600))
    engine=ocr_engine();rows=None;rect=None
    # White transparent logos disappear on white, black ones on black. OCR a
    # composited view, but return the original artwork without recolouring it.
    for background in ('white','black'):
        view=Image.new('RGBA',image.size,background);view.alpha_composite(image)
        detected=engine(view.convert('RGB'))
        try:rect=locate(image,brand,detected);rows=detected;break
        except ValueError:continue
    if rect is None:raise ValueError('未识别到与品牌名匹配的清晰字标，请换原图或手动框选。')
    if (rect[2]-rect[0])*(rect[3]-rect[1])<image.width*image.height*.035 or rect[2]-rect[0]<image.width*.2:
        raise ValueError('品牌字样占比过小，可能是商品照片而不是独立 Logo；改用原片抠图。')
    cutout=crop_wordmark(image,brand,rows,whole_asset=True)
    out=io.BytesIO();cutout.save(out,format='PNG')
    return {'png':base64.b64encode(out.getvalue()).decode(),'match_verified':True,'width':cutout.width,'height':cutout.height}


def detect_video(file,brand):
    import base64
    import io
    import subprocess
    root=Path(__file__).resolve().parents[1]
    ffmpeg=root/'tools/ffmpeg/bin/ffmpeg.exe';ffprobe=ffmpeg.with_name('ffprobe.exe')
    probe=subprocess.run([str(ffprobe),'-v','error','-show_entries','format=duration','-of','json',str(file)],capture_output=True,timeout=20)
    if probe.returncode:raise ValueError('无法读取原片。')
    duration=float(json.loads(probe.stdout)['format']['duration'])
    if not math.isfinite(duration) or not 0<duration<=900:raise ValueError('自动找 Logo 支持 15 分钟以内原片。')
    engine=ocr_engine();best=None
    times=sorted(set(round(min(duration-.01,t),2) for t in [0,1,3,8,duration*.25,duration*.5,duration*.75,duration-1] if t>=0))
    for at in times:
        result=subprocess.run([str(ffmpeg),'-v','error','-nostdin','-ss',str(at),'-i',str(file),'-frames:v','1','-vf','scale=1600:-2','-f','image2pipe','-vcodec','png','-'],capture_output=True,timeout=25)
        if result.returncode or not result.stdout:continue
        try:
            with Image.open(io.BytesIO(result.stdout)) as source:image=source.convert('RGB')
            cutout=crop_wordmark(image,brand,engine(image))
            area=cutout.width*cutout.height
            if best is None or area>best[0]:best=(area,cutout,at)
        except ValueError:continue
    if best is None:raise ValueError('抽查原片未找到清晰、纯色底品牌 Logo。可改用官网原图，或上传带品牌标识的截图再抠图。')
    out=io.BytesIO();best[1].save(out,format='PNG')
    return {'png':base64.b64encode(out.getvalue()).decode('ascii'),'time':best[2],'sampled_frames':len(times),'match_verified':True}


if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    try:
        value=(detect_video(sys.argv[2],sys.argv[3]) if sys.argv[1]=='--video' else checked_asset(sys.argv[2],sys.argv[3]) if sys.argv[1]=='--asset' else {'rect':detect(sys.argv[1],sys.argv[2])})
        print(json.dumps({'ok':True,**value},ensure_ascii=False))
    except Exception as error:
        print(json.dumps({'ok':False,'error':str(error) if isinstance(error,ValueError) else '本地 Logo 识别失败，请手动框选。'},ensure_ascii=False))
        sys.exit(1)
