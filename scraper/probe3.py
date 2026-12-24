"""Diagnostic: find the full listing pages for CA Store audio and fridges (robots.txt respected via scrape.get)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
def look(path):
    try:
        r = get('https://castore.uz' + path); t = r.text
    except Exception as e:
        print('PAGE', path, repr(e)[:150]); return ''
    cards = t.split('class="product_slider-card')[1:]
    last = max([int(n) for n in re.findall(r'\?PAGEN_\d+=(\d+)', t)] or [1])
    print('PAGE', path, r.status_code, r.url[18:], 'priced', sum('itemprop="price"' in c for c in cards), 'main', 'catalog_main_section_list' in t, 'last', last)
    return t
for path in ['/kholodilniki_1/', '/morozilniki/', '/kholodilniki/fr-type-is-dvukhkamernyy-morozilka-snizu-or-dvukhkamernyy-morozilka-sverkhu/', '/chasy_1/', '/vse-kholodilniki/', '/vse-naushniki/', '/vse-chasy/']:
    look(path)
for path in ['/naushniki/', '/kholodilniki/']:
    t = get('https://castore.uz' + path).text
    links = [l for l in dict.fromkeys(re.findall(r'href="(/[a-z0-9\-_]+/(?:[a-z0-9\-_=]+/)?)"', t)) if not l.startswith('/product/') and re.search(r'naush|garnit|airpod|buds|holod|kholod|moroz|dvukh|odnokam|side', l)]
    print('LINKS', path, links[:40])
    print('MORE', re.findall(r'<a[^>]+href="([^"]+)"[^>]*>\s*(?:Все|Смотреть все|Показать все|Перейти)[^<]{0,40}<', t)[:15])
