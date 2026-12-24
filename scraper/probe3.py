import os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
os.makedirs('docs/data/probe17', exist_ok=True)
sm = get('https://brandstore.uz/sitemap.xml').text
u = re.findall(r'<loc>\s*(https://brandstore\.uz/productPage/[^<\s]+)\s*</loc>', sm)
print('R total', len(u), 'unique', len(set(u)))
print('R first', collections.Counter(x.rsplit('/', 1)[-1].split('-')[0] for x in u).most_common(50))
