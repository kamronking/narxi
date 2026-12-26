"""Candidate stores: robots.txt first; stop if the site refuses the robot. No protection bypass."""
import re, time, requests, urllib.robotparser as rp
from concurrent.futures import ThreadPoolExecutor
UA='NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H={'User-Agent':UA,'Accept-Language':'ru-RU,ru;q=0.9'}
C="""elmakon.uz asaxiy.uz texnopark.uz hometech.uz artel.uz shop.artelelectronics.com shivaki.uz roison.uz immer.uz welkin.uz goodwell.uz
technostore.uz itstore.uz pcshop.uz megabyte.uz ofisnik.uz nout.uz laptop.uz topnout.uz maxcore.uz compix.uz mactime.uz applepark.uz
gsm.uz xiaomi.uz mi-home.uz honor.uz dji.uz playshop.uz gamezone.uz technoplaza.uz uytexnika.uz mediamart.uz bestbuy.uz elektromarket.uz
texnomarket.uz lg-store.uz hofmann.uz kitchen.uz smarton.uz istudio.uz chakana.uz sebomarket.uz holodilnik.uz televizor.uz konditsioner.uz""".split()
def g(u):
    time.sleep(1.2)
    return requests.get(u,headers=H,timeout=20)
def one(d):
    out=[]
    try:
        r=g(f'https://{d}/robots.txt')
        if r.status_code in (401,403,429) or r.status_code>=500: return [f'R {d} refused {r.status_code}']
        p=rp.RobotFileParser(); p.parse(r.text.splitlines() if r.status_code==200 else [])
        if not p.can_fetch(UA,f'https://{d}/'): return [f'R {d} robots disallow']
        h=g(f'https://{d}/'); t=h.text
        m=re.search(r'<title[^>]*>(.*?)</title>',t,re.S)
        out.append(f"R {d} {h.status_code} {h.url} len {len(t)} {h.headers.get('server')} sum {len(re.findall(r'сум|so.m',t,re.I))} ld {t.count('application/ld+json')} "
                   f"woo {int('woocommerce' in t.lower())} bitrix {int('/bitrix/' in t)} next {int('__NEXT_DATA__' in t or '__next_f' in t)} | {m.group(1).strip()[:90] if m else None}")
        if h.status_code!=200: return out
        base='/'.join(h.url.split('/')[:3])
        for path in ['/products.json?limit=3','/wp-json/wc/store/v1/products?per_page=3','/sitemap.xml']:
            if not p.can_fetch(UA,base+path): out.append(f'A {d} {path} disallowed'); continue
            x=g(base+path)
            if x.status_code==200 and 'text/html' not in x.headers.get('content-type',''):
                out.append(f"A {d} {path.split('?')[0]} {len(x.text)} {x.text[:600]!r}")
    except Exception as e:
        out.append(f'R {d} ERR {type(e).__name__}')
    return out
with ThreadPoolExecutor(8) as ex:
    for lines in ex.map(one,C):
        for l in lines: print(l,flush=True)
