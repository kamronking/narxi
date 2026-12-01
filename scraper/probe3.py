"""Diagnose: why does beeline() return 0 items now? Dump live markup of a category page."""
import json, re, os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from scrape import H, allowed
OUT = 'docs/data/probe17'; os.makedirs(OUT, exist_ok=True); res = {}

cat_url = 'https://market.beeline.uz/smartfony'
for u in ['https://market.beeline.uz/robots.txt', cat_url]:
    try:
        r = requests.get(u, headers=H, timeout=30)
        t = r.text
        info = {'st': r.status_code, 'final': r.url, 'ct': r.headers.get('content-type'),
                'allowed': allowed(u), 'len': len(t),
                'challenge': bool(re.search(r'challenge|captcha|Just a moment|cf-', t, re.I))}
        if u == cat_url:
            info['has_product-card'] = t.count('product-card')
            info['has_absolute_inset'] = t.count('class="absolute inset-0')
            info['has_NUXT_DATA'] = ('__NUXT_DATA__' in t)
            info['has_product_card__name'] = t.count('product-card__name')
            info['has_sum'] = len(re.findall('сум', t))
            info['sample_anchors'] = re.findall(r'<a href="(/[^"]{3,80})"[^>]{0,120}', t)[:12]
            info['class_card_hits'] = sorted(set(re.findall(r'class="([^"]*(?:product|card)[^"]*)"', t)))[:25]
            idx = t.find('/smartfon')
            info['around_first_product'] = t[max(0, idx-400):idx+600] if idx > -1 else None
            info['head'] = t[:1200]
        res[u] = info
    except Exception as e:
        res[u] = {'err': repr(e)[:200]}

json.dump(res, open(OUT + '/summary.json', 'w'), ensure_ascii=False, indent=1)
print('ok')
