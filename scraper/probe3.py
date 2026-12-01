"""Validate the fixed beeline() against the live site."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from scrape import beeline
OUT = 'docs/data/probe17'; os.makedirs(OUT, exist_ok=True)
items, rep = beeline()
out = {'rep': rep, 'n_items': len(items), 'sample': items[:3]}
json.dump(out, open(OUT + '/summary.json', 'w'), ensure_ascii=False, indent=1)
print('ok', len(items))
