import os, sys, random, collections
sys.path.insert(0, os.path.dirname(__file__))
import two_new as s
os.makedirs('docs/data/probe17', exist_ok=True)
for name, fn in (('pcmarket', s.pcmarket), ('brandstore', lambda: s.brandstore(limit=90))):
    items, rep = fn()
    print('R', name, rep)
    print('R', name, 'stock', collections.Counter(i['stock'] for i in items), 'img', sum(bool(i['img']) for i in items), 'keyed', sum(bool(s.key_for(i)) for i in items))
    random.seed(1)
    for c in ('phones', 'laptops', 'monitors', 'tv', 'tablets', 'printers', 'audio', 'other'):
        l = [i for i in items if i['cat'] == c]
        for i in random.sample(l, min(4, len(l))):
            print('R ', c, i['price'], i['stock'], i['title'][:90], '|', s.key_for(i), '|', str(i['img'])[:90])
