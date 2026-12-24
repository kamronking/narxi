"""Diagnostic: what woot, castore and ispace return to the robot (robots.txt respected via scrape.get)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import get
OUT = 'docs/data/probe17'; os.makedirs(OUT, exist_ok=True)
res = {}
for name, url in [('woot', 'https://www.woot.uz/'), ('woot_robots', 'https://www.woot.uz/robots.txt'),
                  ('castore', 'https://castore.uz/vse-smartfony/'), ('castore_robots', 'https://castore.uz/robots.txt'),
                  ('ispace', 'https://ispace.uz/category/iphone'), ('ispace_robots', 'https://ispace.uz/robots.txt')]:
    try:
        r = get(url)
        t = r.text
        m = re.search(r'<title[^>]*>(.*?)</title>', t, re.S)
        res[name] = {'status': r.status_code, 'final_url': r.url, 'len': len(t), 'server': r.headers.get('server'),
                     'title': m.group(1).strip()[:200] if m else None}
        open(f'{OUT}/{name}.txt', 'w').write(t[:600000])
    except Exception as e:
        res[name] = {'error': repr(e)[:400]}
json.dump(res, open(OUT + '/summary.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
