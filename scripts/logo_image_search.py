"""Bounded public image search; no keys, cookies, CAPTCHA solving or generated logos."""
import html
import json
import re
import urllib.error
import urllib.request
from urllib.parse import quote, urlsplit, parse_qs
from html.parser import HTMLParser


class GoogleLinks(HTMLParser):
    def __init__(self):
        super().__init__(); self.urls=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='a':
            q=parse_qs(urlsplit(a.get('href','')).query)
            self.urls.extend(q.get('imgurl',[]))


def image_urls(text, provider):
    """Extract original image URLs, never inline thumbnails or result-page screenshots."""
    urls=[]
    if provider=='google':
        parser=GoogleLinks();parser.feed(text);urls.extend(parser.urls)
        # Google's embedded image metadata includes [originalURL,width,height].
        for match in re.finditer(r'\[\s*("https[^"\r\n]+")\s*,\s*(\d+)\s*,\s*(\d+)\s*\]',text):
            try:
                if min(int(match[2]),int(match[3]))<40:continue
                urls.append(json.loads(match[1]))
            except (ValueError,TypeError):continue
    elif provider=='bing':
        for raw in re.findall(r'\bm\s*=\s*([\'"])(.*?)\1',text,re.S):
            try:urls.append(json.loads(html.unescape(raw[1]))['murl'])
            except (ValueError,KeyError,TypeError):continue
    result=[]
    for url in urls:
        if not isinstance(url,str) or len(url)>3000:continue
        host=(urlsplit(url).hostname or '').lower()
        if not url.startswith('https://') or host.endswith(('gstatic.com','google.com','bing.com')):continue
        if url not in result:result.append(url)
        if len(result)>=8:break
    return result


def provider_download(url,limit=4*1024*1024):
    """Proxy-compatible access ONLY to fixed search providers / curated brand sites.

    Arbitrary search-result domains still use the DNS-pinned downloader. No browser
    credentials are sent. Redirects are validated individually and stay allowlisted.
    """
    from brand_logos import HOMES,public_url
    allowed={'www.google.com','www.bing.com'} | {urlsplit(u).hostname for u in HOMES.values()}
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    from urllib.parse import urljoin
    for _ in range(4):
        if urlsplit(url).hostname not in allowed:raise ValueError('该域名不属于预置信任的搜索／品牌站点。')
        url,_,_=public_url(url)
        request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept-Encoding':'identity'})
        try:
            with opener.open(request,timeout=15) as response:
                if int(response.headers.get('Content-Length','0'))>limit:raise ValueError('远程图片超过大小限制。')
                raw=response.read(limit+1)
                if len(raw)>limit:raise ValueError('远程图片超过大小限制。')
                return raw,url,response.headers.get('Content-Type','')
        except urllib.error.HTTPError as error:
            if error.code in (301,302,303,307,308):url=urljoin(url,error.headers.get('Location',''));error.close();continue
            error.close();raise ValueError('搜索／官网返回 HTTP '+str(error.code)) from None
        except (OSError,urllib.error.URLError):raise ValueError('搜索／官网暂时无法访问。') from None
    raise ValueError('搜索／官网跳转过多。')


def search(name):
    errors=[]
    for provider,url in [('google','https://www.google.com/search?tbm=isch&q='+quote(name+' logo')),
                         ('bing','https://www.bing.com/images/search?q='+quote(name+' logo'))]:
        try:
            raw,final,_=provider_download(url)
            text=raw.decode('utf8',errors='replace')
            urls=image_urls(text,provider)
            if not urls:raise ValueError('未得到原图链接，可能是验证码或页面结构变化。')
            return {'provider':provider,'query':name+' logo','urls':urls,'errors':errors}
        except (ValueError,OSError) as error:errors.append(provider+': '+str(error)[:160])
    return {'provider':'','query':name+' logo','urls':[],'errors':errors}
