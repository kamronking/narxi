"""Product data check for candidate stores. robots.txt is respected; no protection bypass."""
import re, time, json, requests, urllib.robotparser as rp
UA='NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H={'User-Agent':UA,'Accept-Language':'ru-RU,ru;q=0.9'}
ROB={}
def g(u):
    b='/'.join(u.split('/')[:3])
    if b not in ROB:
        r=requests.get(b+'/robots.txt',headers=H,timeout=20); p=rp.RobotFileParser()
        p.parse(r.text.splitlines() if r.status_code==200 else []); ROB[b]=p
        print('ROBOTS',b,r.status_code,repr(r.text[:500]) if r.status_code==200 else '')
    if not ROB[b].can_fetch(UA,u): raise PermissionError('robots')
    time.sleep(1.2); return requests.get(u,headers=H,timeout=25)
def locs(t): return [x.replace('&amp;','&') for x in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>',t)]
for d in ['smartonshop.uz','nout.uz','shop.artelelectronics.com','hometech.uz','hofmann.uz','maxcore.uz','welkin.uz','immer.uz','compix.uz']:
    print('=====',d)
    try:
        h=g(f'https://{d}/'); home=h.text
        sm=g(f'https://{d}/sitemap.xml'); urls=locs(sm.text) if sm.status_code==200 else []
        subs=[u for u in urls if u.endswith('.xml')]
        print('sitemap',sm.status_code,len(urls),'subs',subs[:12])
        if subs:
            urls=[]
            for s in ([x for x in subs if 'product' in x.lower()] or subs)[:3]: urls+=locs(g(s).text)
        if not urls:
            urls=[requests.compat.urljoin(h.url,x) for x in re.findall(r'href="([^"#]+)"',home)]
        prod=[u for u in urls if re.search(r'/(product|products|tovar|item|shop|goods|catalog)/[^?]*[^/]/?$',u) or re.search(r'/p/|-\d{3,}/?$',u)]
        print('urls',len(urls),'prod',len(prod),'sample',urls[:3],prod[:3])
        for u in (prod or urls)[len(prod or urls)//2:][:2]:
            r=g(u); t=r.content.decode('utf-8','replace')
            print('PAGE',u,r.status_code,len(t))
            for m in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>',t,re.S):
                if 'Product' in m: print('LD',m.strip()[:700].replace('\n',' '))
            for x in list(re.finditer(r'сум|so.m|UZS|"price"',t))[:4]: print('PR',repr(t[max(0,x.start()-120):x.end()+20]))
        if d=='shop.artelelectronics.com': print('NEXT',re.findall(r'https?://[a-z.-]*api[a-z0-9./_-]*',home)[:6])
    except Exception as e:
        print('ERR',type(e).__name__,e)
