"""Look at the product data of three candidates (robots.txt respected via scrape.get)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
r = get('https://pcmarket.uz/wp-json/wc/store/v1/products?per_page=100')
d = r.json()
print('R pc total', r.headers.get('X-WP-Total'), 'pages', r.headers.get('X-WP-TotalPages'))
x = d[0]; print('R pc', json.dumps({k: x.get(k) for k in ('name','permalink','prices','is_in_stock','categories')}, ensure_ascii=False)[:900])
print('R pc currencies', sorted({p['prices']['currency_code'] for p in d}), 'instock', sum(p['is_in_stock'] for p in d), 'zero', sum(p['prices']['price'] in ('0','') for p in d))
for p in d[:8]: print('R pc', p['prices']['price'], p['name'][:80], [c['name'] for c in p['categories']][:3])
for host in ['samsungstore.uz', 'brandstore.uz']:
    print('R', host, 'robots', get(f'https://{host}/robots.txt').text[:600].replace('\n', ' ; '))
    sm = get(f'https://{host}/sitemap.xml').text
    locs = re.findall(r'<loc>\s*([^<]+?)\s*</loc>', sm)
    prods = [u for u in locs if re.search(r'/(product|products|shop)/|iphone|galaxy|noutbuk|monitor', u, re.I)]
    print('R', host, 'locs', len(locs), 'prodlike', len(prods), prods[:6], prods[-4:])
    for u in ([u for u in prods if re.search(r'/product', u)] or prods)[-3:]:
        try:
            t = get(u).text
            ld = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S)
            print('R', host, 'PAGE', u, len(t), [b[:700].replace('\n', ' ') for b in ld if 'Product' in b][:1], 'sum', re.findall(r'[\d\s\xa0]{6,}\s*(?:сум|so.m|UZS)', t)[:3])
        except Exception as e:
            print('R', host, u, repr(e)[:100])
