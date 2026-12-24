import os, sys, collections, html
sys.path.insert(0, os.path.dirname(__file__))
import two_new as s
os.makedirs('docs/data/probe17', exist_ok=True)
cnt = collections.Counter(); ex = {}
for page in range(1, 22):
    for p in s.get(f'https://pcmarket.uz/wp-json/wc/store/v1/products?per_page=100&page={page}').json():
        k = ' > '.join(html.unescape(c['name']) for c in p['categories'])
        cnt[k] += 1; ex.setdefault(k, html.unescape(p['name'])[:70])
for k, v in cnt.most_common(70):
    print('R', v, k, '::', ex[k])
print('R cats', len(cnt))
