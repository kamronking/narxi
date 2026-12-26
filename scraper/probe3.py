import re, time, json, requests
UA='NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H={'User-Agent':UA,'Accept-Language':'ru-RU,ru;q=0.9'}
def g(u): time.sleep(1.2); return requests.get(u,headers=H,timeout=25).content.decode('utf-8','replace')
for u in re.findall(r'<loc>([^<]*/product/[^<]+)',g('https://nout.uz/product-sitemap.xml'))[-3:]:
    t=g(u); m=re.search(r'class="summary.{0,4000}',t,re.S)
    print('NOUT',u,'prices',re.findall(r'woocommerce-Price-amount amount">(?:<bdi>)?([^<]+)',t)[:8],'ld_offers','"offers"' in t, json.dumps((m.group(0) if m else '')[:700],ensure_ascii=False))
    i=t.find('product:price'); print('NOUTMETA',json.dumps(t[i-100:i+200] if i>0 else '',ensure_ascii=False))
u=re.findall(r'<loc>(https://www\.hofmann\.uz/product/[^<]+)',g('https://www.hofmann.uz/sitemap-0.xml'))
print('HOFN',len(u))
for x in u[:3]:
    t=g(x); print('HOF',re.findall(r'<title>([^<]+)',t)[:1],re.findall(r'<h1[^>]*>(.*?)</h1>',t,re.S)[:1],re.findall(r'og:image" content="([^"]+)',t)[:1],re.findall(r'<img[^>]*src="([^"]+)"',t)[:4],re.findall(r'(нет в наличии|в наличии|Нет в наличии|Купить|корзин)',t)[:4])
for d in ['hometech.uz','maxcore.uz']:
    t=g(f'https://{d}/categories/'); c=sorted(set(re.findall(r'href="(?:https://%s)?(/proposals/[^"?#]+/)"'%d.replace('.',r'\.'),t)))
    print('CATL',d,len(c),c[:200])
    if d=='maxcore.uz':
        tot=pr=0
        for x in c[:25]:
            t=g(f'https://{d}{x}'); blocks=t.split('class="product-item__body"')[1:]
            tot+=len(blocks); pr+=sum(1 for b in blocks if re.search(r'proposal-price.*?\d[\d ]+ <span>сум',b[:2500],re.S))
        print('CATP',d,'blocks',tot,'priced',pr)
