import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import probe_copy as s
for n, f in (('smarton', lambda: s.smarton(40)), ('hofmann', lambda: s.hofmann(60)), ('hometech', s.hometech), ('maxcore', s.maxcore)):
    it, rep = f()
    ok = [i for i in it if i['stock'] == 'ok']
    print('T', n, 'items', len(it), 'instock', len(ok), 'pages', rep['pages'], 'listed', rep.get('listed'), rep['per_cat'], rep['errors'][:3])
    for i in ok[::max(1, len(ok)//8)][:8]:
        print('S', n, i['cat'], i['price'], i['title'][:70], '|', s.key_for(i), '| img', bool(i['img']))
