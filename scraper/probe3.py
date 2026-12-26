import re, requests, time, urllib.robotparser as rp
UA='NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H={'User-Agent':UA,'Accept-Language':'ru-RU,ru;q=0.9'}
for u in ['https://www.woot.uz/robots.txt','https://www.woot.uz/','https://ispace.uz/robots.txt','https://ispace.uz/category/iphone']:
    try:
        r=requests.get(u,headers=H,timeout=30); t=r.text
        print('T',u,r.status_code,r.url,len(t),r.headers.get('server'),re.findall(r'<title[^>]*>(.*?)</title>',t,re.S)[:1])
        if u.endswith('robots.txt'): print('T',repr(t[:600]))
        else: print('T menu',len(re.findall('ty-menu__submenu-link',t)),'gl',t.count('ut2-gl__item'),'cards',t.count('carousel-product'),'dt',sorted(set(re.findall(r'data-test="([^"]*(?:product|card)[^"]*)"',t)))[:12],'hrefs',re.findall(r'href="(/(?:product|category)/[^"]+)"',t)[:6])
    except Exception as e: print('T',u,'ERR',type(e).__name__,str(e)[:150])
    time.sleep(2)
