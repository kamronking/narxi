"""Diagnostic: one whole CA Store card, images stripped (robots.txt respected via scrape.get)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
t = get('https://castore.uz/vse-smartfony/').text
cards = t.split('class="product_slider-card')[1:]
print('CARDS', len(cards))
for c in cards[:2]:
    c = re.sub(r'<img.*?/>', '', c, flags=re.S)
    c = re.sub(r'<div data-index="\d+" class="ca_slider_fence_item"></div>', '', c)
    print('=== CARD'); print(re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t]+', ' ', c))[:7000])
