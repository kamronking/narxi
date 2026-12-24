"""Validate the fixed castore() against the live site."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from castore_fixed import castore, key_for
os.makedirs('docs/data/probe17', exist_ok=True)
items, rep = castore()
print('RESULT', json.dumps({'n': len(items), 'rep': rep, 'plans': sum(1 for i in items if i.get('plans')), 'old': sum(1 for i in items if i.get('old'))}, ensure_ascii=False))
random.seed(1)
for cat in ('watches', 'audio', 'fridges'):
    xs = [i for i in items if i['cat'] == cat]
    for i in random.sample(xs, min(8, len(xs))):
        print('ITEM', cat, i['price'], i.get('old'), i['title'])
