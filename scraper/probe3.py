"""Diagnostic: structure of CA Store audio, watch and fridge pages (robots.txt respected via scrape.get)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
for slug in ['kholodilniki', 'naushniki', 'smart-chasy', 'umnye-chasy', 'audiotekhnika']:
    t = get(f'https://castore.uz/{slug}/').text
    body = t[t.find('<body'):]
    cards = body.split('class="product_slider-card')[1:]
    print('SLUG', slug, 'cards', len(cards), 'withprice', sum('itemprop="price"' in c for c in cards), 'pagen', sorted(set(re.findall(r'href="(/[^"?]+/\?PAGEN_\d+=\d+)"', t)))[-2:])
    i = t.find('id="catalog_main_section_list"')
    print(' main_list', i >= 0)
    print(' subs', sorted(set(re.findall(rf'href="(/(?:{slug})/[a-z0-9\-_]+/)"', t)))[:30])
    print(' catlinks', sorted(set(re.findall(r'href="(/[a-z0-9\-_]*(?:holodil|kholod|morozil|naushnik|chasy|braslet)[a-z0-9\-_]*/)"', t)))[:30])
