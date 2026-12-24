"""Diagnostic: CA Store card markup (robots.txt respected via scrape.get)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
t = get('https://castore.uz/vse-smartfony/').text
body = t[t.find('<body'):]
for k in ['schema.org/Product', 'itemprop="price"', 'itemprop="name"', 'href="/product/', 'PAGEN_', 'ca_price', 'ca_credit', 'сум', 'Нет в наличии', 'data-price', 'application/ld+json']:
    print('COUNT', k, body.count(k))
for k in ['schema.org/Product', 'ca_price', 'href="/product/', 'PAGEN_']:
    i = body.find(k)
    if i >= 0:
        print('=== AROUND', k); print(body[max(0, i - 600): i + 3500])
