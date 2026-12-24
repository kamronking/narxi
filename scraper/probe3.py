"""Diagnostic: CA Store old-price markup and the empty categories (robots.txt respected via scrape.get)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
t = get('https://castore.uz/vse-noutbuki/').text
i = t.find('class="ca_price_tag_old')
print('=== OLD'); print(t[max(0, i - 500):i + 900] if i >= 0 else 'none')
for slug in ['kholodilniki', 'naushniki-i-garnitury', 'smart-chasy']:
    r = get(f'https://castore.uz/{slug}/'); x = r.text
    print('SLUG', slug, r.status_code, r.url, len(x), 'cards', x.count('class="product_slider-card'), re.findall(r'<title>(.*?)</title>', x, re.S)[:1])
h = get('https://castore.uz/').text
print('LINKS', sorted(set(l for l in re.findall(r'href="(/[a-z0-9\-/]+/)"', h) if re.search(r'holod|kholod|naush|chas|watch|audio', l)))[:40])
