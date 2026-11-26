"""Shared canvas geometry for preview, text, logos and video export."""
import re

SIZES={'3:4':(1080,1440),'9:16':(1080,1920),'1:1':(1080,1080),'16:9':(1920,1080)}


def geometry(config=None):
    config=config or {};style=config.get('typography',config)
    ratio=style.get('output_ratio','3:4');fit=style.get('video_fit','contain')
    if not isinstance(ratio,str) or not isinstance(fit,str) or ratio not in SIZES or fit not in {'contain','cover'}:raise ValueError('请选择支持的成片比例和画面适配方式。')
    width,height=SIZES[ratio];logical=round(height/width*1080/2)*2
    factor=logical/1440
    return {'ratio':ratio,'fit':fit,'width':width,'height':height,'logical_height':logical,
            'factor':factor,'font_scale':min(1,factor),'video_y':round(410*factor/2)*2,'video_height':round(608*factor/2)*2}


def transform_ass(text,config):
    g=geometry(config)
    if g['logical_height']==1440:return text
    text=text.replace('PlayResY: 1440','PlayResY: '+str(g['logical_height']))
    text=re.sub(r'\\pos\(([-\d.]+),([-\d.]+)\)',lambda m:r'\pos('+m[1]+','+str(round(float(m[2])*g['factor']))+')',text)
    text=re.sub(r'\\fs(\d+(?:\.\d+)?)',lambda m:r'\fs'+str(round(float(m[1])*g['font_scale'],2)),text)
    return text
