"""Validate the fixed castore() against the live site."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import castore, get
os.makedirs('docs/data/probe17', exist_ok=True)
items, rep = castore()
print('RESULT', json.dumps({'n': len(items), 'rep': rep, 'plans': sum(1 for i in items if i.get('plans')), 'old': sum(1 for i in items if i.get('old')), 'img': sum(1 for i in items if i.get('img')), 'out': sum(1 for i in items if i['stock']=='out')}, ensure_ascii=False))
for i in items[:3] + items[-3:]: print('ITEM', json.dumps(i, ensure_ascii=False))
t = get('https://castore.uz/vse-noutbuki/').text
print('OLDCLASSES', sorted(set(re.findall(r'class="([^"]*old[^"]*)"', t)))[:20])
