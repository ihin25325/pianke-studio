"""Deterministic failure explanations; never claim a model fixed a job."""
import re


def redact(value):
    text=str(value)
    text=re.sub(r'(?i)(password|passwd|token|api[_-]?key|secret)\s*[:=]\s*[\w./+-]+', r'\1=[已隐藏]', text)
    text=re.sub(r'(?i)(?:bearer\s+\S+|sk-[\w-]+|gh[pousr]_[\w]+|github_pat_[\w]+)', '[密钥已隐藏]', text)
    text=re.sub(r'https?://[^\s\'"<>]+', '[链接已隐藏]', text)
    text=re.sub(r'[A-Za-z]:[\\/][^\r\n\'"<>]*', '[本机路径已隐藏]', text)
    text=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[邮箱已隐藏]', text)
    return text[-900:]


def explain(message,stage=''):
    text=str(message).lower()
    rules=[
        ('font',('字体','font','.ttf','.otf'), '所选字体不完整，无法排版导出', '打开“字体与风格”选择已安装字体，或使用包含完整字体库的新版便携包。'),
        ('range',('起止','超出原片','时段','duration','end time'), '剪辑时段与原片长度不匹配', '在商品详情重新设置起止时间，结束时间不能超过原片长度。'),
        ('space',('no space','disk full','空间不足'), '保存磁盘空间不足', '释放保存目录所在磁盘空间，或在“保存路径”切换磁盘后重做。'),
        ('permission',('permission denied','拒绝访问','权限'), '无法写入素材或成片目录', '关闭占用文件的程序，在“保存路径”选择当前账号可写的目录后重做。'),
        ('api',('deepseek','api','401','402','429','额度','余额'), '云端复核未完成', '打开“API 接入”检查连接、余额和本机每日调用上限；原素材仍保留。'),
        ('quality',('黑屏','水印','片头','人工核对'), '暂未找到可安全自动使用的片段', '在详情核对分析画面，手动选取干净时段，或更换素材；不会自动擦除水印。'),
        ('source',('下载','检索','匹配','登录','not available','403','404'), '素材暂时无法获取或不能确认匹配', '检查候选链接和型号，采用可访问且有权使用的素材，再重新制作。'),
        ('media',('ffmpeg','ffprobe','invalid data','audio','音轨'), '媒体组件或原片解码异常', '检查／修复媒体组件；若仍失败，请换一条能正常播放的原片。'),
    ]
    for code,terms,cause,action in rules:
        if any(term in text for term in terms):break
    else:code,cause,action='unknown','制作中遇到未识别错误','原片和旧成片未删除。查看下方技术详情；开启 DeepSeek 自动辅助后，未知错误可获得额外分析。'
    return {'code':code,'cause':cause,'action':action,'source':'local','stage':stage,'technical':redact(message)}
