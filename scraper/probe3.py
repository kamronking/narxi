"""Candidate stores: robots.txt first; stop if the site refuses the robot. No protection bypass."""
import os, re, sys, time, requests, urllib.robotparser as rp
os.makedirs('docs/data/probe17', exist_ok=True)
UA='NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H={'User-Agent':UA,'Accept-Language':'ru-RU,ru;q=0.9'}
C="""ishonch.uz goodzone.uz sello.uz gammatech.uz maxprofit.uz sitronic.uz dunno.uz ubuy.uz allgood.uz texnoboom.uz macstore.uz ishop.uz istore.uz mi.uz brandstore.uz technomax.uz malika.uz baraka.uz notebook.uz pcmarket.uz compday.uz mobi.uz phonex.uz samsungstore.uz artelshop.uz shop.artelgroup.org premier.uz rulon.uz bozor.com zoodmall.uz""".split()
def g(u):
    time.sleep(1)
    return requests.get(u,headers=H,timeout=20)
for d in C:
    try:
        r=g(f'https://{d}/robots.txt')
        if r.status_code in (401,403,429) or r.status_code>=500: print('R',d,'refused',r.status_code); continue
        p=rp.RobotFileParser(); p.parse(r.text.splitlines() if r.status_code==200 else [])
        if not p.can_fetch(UA,f'https://{d}/'): print('R',d,'robots disallow'); continue
        h=g(f'https://{d}/'); t=h.text
        m=re.search(r'<title[^>]*>(.*?)</title>',t,re.S)
        print('R',d,h.status_code,h.url,len(t),h.headers.get('server'),'sum',len(re.findall(r'сум|so.m',t,re.I)),'ld',t.count('application/ld+json'),
              'woo',int('woocommerce' in t.lower()),'shopify',int('cdn.shopify' in t),'bitrix',int('/bitrix/' in t),'opencart',int('route=' in t),'next',int('__NEXT_DATA__' in t or '__next_f' in t),'nuxt',int('__NUXT' in t),'|',(m.group(1).strip()[:90] if m else None))
        if h.status_code!=200: continue
        for path in ['/products.json?limit=3','/wp-json/wc/store/v1/products?per_page=3','/sitemap.xml']:
            u=h.url.rstrip('/').split('/')
            u='/'.join(u[:3])+path
            if not p.can_fetch(UA,u): continue
            x=g(u)
            if x.status_code==200: print('A',d,path.split('?')[0],len(x.text),x.headers.get('content-type'),x.text[:250].replace('\n',' '))
    except Exception as e:
        print('R',d,'ERR',type(e).__name__)
