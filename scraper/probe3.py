"""Dump the first beeline product-card chunk exactly as the scraper splits it."""
import json, re, os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from scrape import H
OUT = 'docs/data/probe17'; os.makedirs(OUT, exist_ok=True)
t = requests.get('https://market.beeline.uz/smartfony', headers=H, timeout=30).text
chunks = t.split('class="product-card ')
res = {'n_chunks': len(chunks)}
if len(chunks) > 1:
    c = chunks[1]
    res['first_chunk_head'] = c[:1400]
    res['anchors_in_chunk'] = re.findall(r'<a [^>]{0,200}>', c)[:6]
    res['price_context'] = None
    m = re.search(r'сум', c)
    if m: res['price_context'] = c[max(0, m.start()-220):m.start()+10]
    res['name_m'] = bool(re.search(r'product-card__name[^>]*>([^<]+)</', c))
json.dump(res, open(OUT + '/summary.json', 'w'), ensure_ascii=False, indent=1)
print('ok', len(chunks))
