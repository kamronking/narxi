import os, sys, collections, json, random
sys.path.insert(0, os.path.dirname(__file__))
import two_new as s
os.makedirs('docs/data/probe17', exist_ok=True)
items, rep = s.pcmarket()
print('R', rep['per_cat'], rep['errors'], rep['items'])
mine = {}
for i in items:
    k = s.key_for(i)
    if k and i['cat'] != 'other': mine.setdefault(k, i)
random.seed(2)
for c in ('laptops', 'monitors', 'printers'):
    l = [(k, i) for k, i in mine.items() if i['cat'] == c]
    others = set()
    try:
        for p in json.load(open(f'docs/data/v2/c/{c}.json')): others.add(p['key'])
    except Exception as e: print('R', e)
    m = [(k, i) for k, i in l if k in others]
    print('R', c, 'keys', len(l), 'match existing', len(m))
    for k, i in random.sample(l, min(4, len(l))): print('R  ', i['title'][:80], '|', k)
    for k, i in random.sample(m, min(4, len(m))): print('R  MATCH', i['price'], i['title'][:80], '|', k)
