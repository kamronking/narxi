"""Narxi price robot.

Collects smartphone prices from stores that allow it (robots.txt respected, honest bot name),
groups the same model across stores, and keeps a daily price history.
Outputs (served by GitHub Pages):
  docs/data/latest.json   - current offers grouped by model
  docs/data/history.json  - {model_key: {date: {store: price}}}
  docs/data/report.json   - what the robot saw (for debugging)
"""
import json, re, time, unicodedata, datetime as dt, pathlib, urllib.robotparser as rp
import requests
from laptopkey import laptop_key

UA = 'NarxiBot/0.1 (+https://github.com/kamronking/narxi; price comparison)'
H = {'User-Agent': UA, 'Accept-Language': 'ru-RU,ru;q=0.9'}
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'docs' / 'data'
OUT.mkdir(parents=True, exist_ok=True)
TZ = dt.timezone(dt.timedelta(hours=5))
NOW = dt.datetime.now(TZ)
TODAY = NOW.strftime('%Y-%m-%d')
REPORT = {'started': NOW.isoformat(), 'stores': {}}
DELAY = 1.2

_robots = {}
def allowed(url):
    host = re.match(r'https?://[^/]+', url).group(0)
    if host not in _robots:
        r = rp.RobotFileParser()
        try:
            resp = requests.get(host + '/robots.txt', headers=H, timeout=20)
            r.parse(resp.text.splitlines() if resp.status_code == 200 else [])
        except Exception:
            r.parse([])
        _robots[host] = r
    return _robots[host].can_fetch(UA, url)

def get(url, **kw):
    if not allowed(url):
        raise PermissionError('robots.txt disallows ' + url)
    # one calm retry on a network hiccup (some stores time out now and then); errors from the site itself are not retried
    for attempt in (1, 2):
        time.sleep(DELAY if attempt == 1 else 15)
        try:
            return requests.get(url, headers=H, timeout=30, **kw)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2: raise

# ---------------- model key normalisation ----------------
COLORS = r'(?<![a-zа-я0-9])(черн\w*|бел\w*|сер\w*|сини\w*|син\w*|голуб\w*|зел\w*|красн\w*|розов\w*|фиолет\w*|золот\w*|желт\w*|оранж\w*|бирюз\w*|graphite|black|white|blue|green|red|pink|purple|gold|silver|gray|grey|titanium|natural|desert|teal|ultramarine|midnight|starlight|space|cosmic|deep|sky|night|star|lavender|mint|cream|coral|navy|violet|yellow|orange|burgundy|glacier|cobalt|charcoal|shadow|cloud|sunrise|velvet|graygreen|icyblue|icy|iceblue|lilac|awesome|silverblue|whitesilver|mist|sage|golden|lightgray|olive|blueberry|космическ\w*|глубок\w*|небесн\w*|натурал\w*|титан\w*|пустын\w*)(?![a-zа-я0-9])'
DROP = r'\b(смартфон|телефон|мобильный|сотовый|apple|global|version|ru|eac|esim|sim|dual|nfc|new|новый)\b'

def storage(t):
    t = t.replace('тб', 'tb').replace('гб', 'gb')
    sizes = {x for x in re.findall(r'(?<!\d)(32|64|128|256|512|1024)(?!\d)', t)}
    if re.search(r'(?<!\d)(64|128|256|512)\s*/\s*(128|256|512|1)\s*(gb|tb)', t) or len(sizes) > 1:
        return None, None, -1, -1  # several storage options in one title -> ambiguous
    m = re.search(r'(?<!\d)(\d{1,2})\s*/\s*(\d{2,4}|1)\s*(gb|tb)?', t)
    if m:
        ram, st = m.group(1), m.group(2)
        st = '1024' if (m.group(3) == 'tb' or st == '1') else st
        return ram, st, m.start(), m.end()
    m = re.search(r'(\d{2,4}|1|2)\s*(gb|tb)', t)
    if m:
        st = str(int(m.group(1)) * 1024) if m.group(2) == 'tb' else m.group(1)
        if int(st) >= 32:
            return None, st, m.start(), m.end()
    return None, None, -1, -1

def model_key(name):
    t = name.lower().replace('ё', 'е')
    t = re.sub(r'[“”"«»(),]', ' ', t)
    ram, st, a, b = storage(t)
    base = t[:a] if a >= 0 else t
    base = re.sub(DROP, ' ', base)
    base = re.sub(COLORS, ' ', base)
    base = re.sub(r'\b5g\b|\b4g\b|(?<![a-zа-я0-9])5г(?![a-zа-я0-9])', ' ', base)
    base = re.sub(r'[^a-zа-я0-9+ ]', ' ', base)
    base = re.sub(r'\s+', ' ', base).strip()
    if not base or not st:
        return None
    return f'{base} {st}gb'

def cut_name(title):
    low = re.sub(r'[“”"«»(),]', ' ', title.lower().replace('ё', 'е')).replace('тб', 'tb').replace('гб', 'gb')
    _, st, a, b = storage(low)
    return title[:b].strip() if st and b > 0 else title

def pretty(name):
    n = re.sub(r'\s+', ' ', name).strip()
    n = re.sub(r'(?i)^смартфон\s+', '', n)
    return n

# ---------------- categories ----------------
# id: (uz, ru, texnomart parent slugs, olcha category-name regex)
CATS = {
 'phones':   ("Smartfonlar", "Смартфоны", ['smartfony'], r'смартфон'),
 'laptops':  ("Noutbuklar", "Ноутбуки", ['noutbuki'], r'ноутбук'),
 'tablets':  ("Planshetlar", "Планшеты", ['planshety'], r'планшет'),
 'tv':       ("Televizorlar", "Телевизоры", ['televizory'], r'телевизор'),
 'monitors': ("Monitorlar", "Мониторы", ['monitory'], r'монитор'),
 'audio':    ("Quloqchin va kolonkalar", "Наушники и колонки", ['naushniki', 'bluetooth-kolonki', 'kompyuternye-kolonki'], r'наушник|колонк|гарнитур|саундбар'),
 'watches':  ("Smart soatlar", "Смарт-часы", ['smart-chasy'], r'смарт.?час|умные час|фитнес'),
 'fridges':  ("Muzlatgichlar", "Холодильники", ['holodilniki', 'morozilniki'], r'холодильн|морозил'),
 'washers':  ("Kir yuvish mashinalari", "Стиральные машины", ['stiralnaja-mashina', 'sushilnye-mashiny'], r'стиральн|сушильн'),
 'ac':       ("Konditsionerlar", "Кондиционеры", ['kondicionery'], r'кондиционер'),
 'home':     ("Changyutgich va dazmollar", "Пылесосы и утюги", ['pylesosy', 'utyugi'], r'пылесос|утюг|отпаривател|парогенератор'),
 'kitchen':  ("Kichik oshxona texnikasi", "Техника для кухни", ['mikrovolnovye-pechi', 'multivarki', 'elektrochainiki', 'blender', 'kofemashiny-i-kofevarki', 'myasorubki', 'tostery', 'miksery', 'sokovyzhimalki', 'gril', 'hlebopechi', 'parovarki'],
              r'микроволн|мультивар|чайник|блендер|кофе|мясоруб|тостер|миксер|соковыжим|гриль|хлебопеч|пароварк|аэрогрил|фритюр|кухонн\w* комбайн'),
 'stoves':   ("Plita va o'rnatiladigan", "Плиты и встройка", ['gazovye-plity', 'duhovki', 'varochnye-paneli', 'vytyazhki', 'posudomoechnye-mashiny'], r'плит|духов|варочн|вытяжк|посудомо'),
 'climate':  ("Isitgich va ventilyatorlar", "Климат", ['obogrevateli', 'ventilyatory', 'vodonagrevateli', 'uvlazhniteli-vozduha'], r'обогрев|вентилятор|водонагрев|увлажн|очистител'),
 'care':     ("Go'zallik texnikasi", "Красота и уход", ['feny', 'vypryamiteli-dlya-volos', 'trimmeri', 'elektrobritvy'], r'\bфен|выпрями|триммер|бритв|эпилят|стайлер|плойк'),
 'printers': ("Printerlar", "Принтеры", ['printery-i-mfu'], r'принтер|мфу'),
}
CAT_RE = [(cid, re.compile(v[3], re.I)) for cid, v in CATS.items()]
def cat_of_name(n):
    n = (n or '').lower()
    for cid, r in CAT_RE:
        if r.search(n):
            return cid
    return 'other'

LATIN_COLORS = r'^(black|white|blue|green|red|pink|purple|gold|silver|gray|grey|graphite|titanium|beige|brown|navy|mint|cream|ivory|inox|dark|light|matte)$'
GENERIC = r'^(smart|tv|led|qled|oled|uhd|hd|fhd|full|ultra|4k|8k|wifi|wi|fi|android|google|webos|tizen|inverter|new|black|white|series|pro|plus|max|mini|lite|air|nfc|bt|bluetooth|wireless|eu|ru|uz|global|version|edition|dual|sim|the|and|for|with|in|led|lcd)$'
# words that make it a different model ("Band 10 Pro" is not "Band 10")
VARIANT = {'pro', 'plus', 'max', 'mini', 'lite', 'air', 'ultra'}
USED = re.compile(r'(?<![а-яa-z])б\s*/\s*у(?![а-яa-z])|refurbished', re.I)
def gen_key(cat, title):
    t = title.lower().replace('ё', 'е')
    toks = re.findall(r'[a-z0-9]+(?:[-.][a-z0-9]+)*', t)
    toks = [x for x in toks if not re.match(LATIN_COLORS, x)]
    codes = sorted({re.sub(r'[-/.]', '', x) for x in toks if re.search(r'[a-z]', x) and re.search(r'\d', x) and len(re.sub(r'[-/.]', '', x)) >= 4
                    and not re.match(r'^(\d+(gb|tb|w|l|kg|hz|mah|btu|mm|cm|inch|ssd|hdd|ddr\d?))+$', re.sub(r'[-/.]', '', x))
                    and not re.match(r'^\d{3,4}x\d{3,4}$', x)})  # screen resolution (1920x1080) is not a model code
    mem = sorted(set(re.findall(r'(?<![a-z0-9])(\d+)\s*(?:gb|tb|гб|тб)', t)))
    brand = next((x for x in toks if re.match(r'^[a-z]{2,}$', x) and not re.match(GENERIC, x)), '')
    if codes:
        return f"{cat}:{brand}:{'+'.join(codes)}" + (':' + '-'.join(mem) if mem else '')
    words = [x for x in toks if x in VARIANT or not re.match(GENERIC, x)]
    if len([w for w in words if w not in VARIANT]) < 2:
        return None
    return f"{cat}:t:" + ' '.join(words)

def clean_name(title):
    n = re.sub(r'\s+', ' ', title).strip()
    n = re.sub(COLORS, '', n, flags=re.I)
    return re.sub(r'\s+', ' ', n).strip(' ,-')

# ---------------- stores ----------------
TM_INST = {}
def tm_inst(html):
    """Texnomart page data carries 'от X сум / N мес.' for some products (by id). Collect exact values."""
    for m in re.finditer(r'axiom_monthly_price:"[^"]*?([\d][\d\s\xa0\u202f]*\d)\s*сум[^"]*?(\d+)\s*мес', html):
        idm = re.search(r',id:(\d+),', html[m.end():m.end() + 900])
        sp = re.search(r'sale_price:(\d+)', html[m.end():m.end() + 1500])
        if idm:
            TM_INST[idm.group(1)] = (int(re.sub(r'\D', '', m.group(1))), int(m.group(2)), int(sp.group(1)) if sp else None)
def tm_list(slug, rep, cap=80):
    items = []; seen_first = None
    for page in range(1, cap):
        url = f'https://texnomart.uz/ru/katalog/{slug}/' + (f'?page={page}' if page > 1 else '')
        try:
            r = get(url)
        except Exception as e:
            rep['errors'].append(f'{url}: {e!r}'[:200]); break
        if r.status_code != 200:
            rep['errors'].append(f'{url}: HTTP {r.status_code}'); break
        got = []
        for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', r.text, re.S):
            try:
                d = json.loads(block)
            except Exception:
                continue
            for x in (d if isinstance(d, list) else [d]):
                if isinstance(x, dict) and x.get('@type') == 'ItemList':
                    for it in x.get('itemListElement', []):
                        p = it.get('item', {}); o = p.get('offers') or {}
                        if not p.get('name') or not o.get('price'):
                            continue
                        got.append({'store': 'texnomart', 'title': p['name'], 'price': int(float(o['price'])),
                                    'old': None, 'url': p.get('url'), 'stock': 'ok' if 'InStock' in str(o.get('availability')) else 'out',
                                    'img': (p.get('image')[0] if isinstance(p.get('image'), list) else p.get('image'))})
        tm_inst(r.text)
        rep['pages'] += 1
        if not got or seen_first == got[0]['url']:
            break
        if page == 1:
            seen_first = got[0]['url']
        items += got
    return items

TM_RE = {
 'phones': r'smartfon', 'laptops': r'noutbu', 'tablets': r'planshet', 'tv': r'televizor|qled-tel|oled-tel',
 'monitors': r'monitor', 'audio': r'naushnik|kolonk', 'watches': r'smart-chas|umnye-chas|umnyj-smart',
 'fridges': r'holodil|morozil', 'washers': r'stiral|sushilnye-mash', 'ac': r'kondicion', 'home': r'pylesos|utyug',
 'kitchen': r'mikrovoln|multivar|chainik|blender|kofemash|kofevar|kofemol|myasoru|toster|mikser|sokovyzh|gril|hlebopech|parovar|aerogril|fritur',
 'stoves': r'plit|duhov|varochn|vytyazh|posudomo', 'climate': r'obogrev|ventilyator|vodonagrev|uvlazhn',
 'care': r'^fen|feny|vypryamit|trimmer|britv', 'printers': r'printer'}
TM_EXCL = r'aksessuar|chehl|derzhatel|sumk|remesh|filtr|kronsht|ramk|prochie|klaviatur|dlya-posudo|dlya-belya|sadovye|kofe$|prigotovlenie|nasadk|kabel|zaryad|steklo|plenk|chashk|kruzhk|monitor-i|ugolnyj|drovyan|pelletn|gril-ugol|skovorod|mashiny-dlya-obzharki'
def tm_slugs():
    r = get('https://texnomart.uz/sitemap-ru-categories.xml')
    slugs = sorted(set(re.findall(r'/ru/katalog/([^/<]+)/', r.text)))
    out = {}
    for sl in slugs:
        low = sl.lower()
        if re.search(TM_EXCL, low):
            continue
        for cid, rx in TM_RE.items():
            if re.search(rx, low):
                out.setdefault(cid, []).append(sl); break
    return out

def texnomart():
    rep = {'pages': 0, 'items': 0, 'errors': [], 'per_cat': {}, 'slugs': {}}
    items, seen = [], set()
    try:
        bycat = tm_slugs()
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'); bycat = {c: v[2] for c, v in CATS.items()}
    for cid in CATS:
        n0 = len(items); slugs = bycat.get(cid, []) or CATS[cid][2]
        rep['slugs'][cid] = len(slugs)
        for slug in slugs:
            for it in tm_list(slug, rep, cap=40):
                if it['url'] in seen:
                    continue
                seen.add(it['url']); it['cat'] = cid; items.append(it)
        rep['per_cat'][cid] = len(items) - n0
    # installments: exact where Texnomart exposes it; otherwise estimate with the store's typical markup (marked est)
    facs = sorted(round(m * n / sp, 2) for m, n, sp in TM_INST.values() if sp)
    mode = max(set(facs), key=facs.count) if len(facs) >= 10 else None
    months = [n for _, n, _ in TM_INST.values()]
    mn = max(set(months), key=months.count) if months else None
    ex = es = 0
    for it in items:
        m = re.search(r'/detail/(\d+)', it.get('url') or '')
        v = TM_INST.get(m.group(1)) if m else None
        if v and (not v[2] or v[2] == it['price']):
            it['inst'], it['instm'] = v[0], v[1]; ex += 1
        elif mode and mn and 1.0 <= mode <= 2.5:
            it['inst'], it['instm'], it['inst_est'] = round(it['price'] * mode / mn), mn, 1; es += 1
    rep['inst'] = {'exact': ex, 'est': es, 'factor': mode, 'months': mn, 'known': len(TM_INST)}
    rep['items'] = len(items)
    rep['errors'] = rep['errors'][:30]
    return items, rep

def olcha():
    rep = {'pages': 0, 'items': 0, 'errors': [], 'per_cat': {}}
    items, seen = [], set()
    page, last = 1, 1
    while page <= last and page < 600:
        url = f'https://mobile.olcha.uz/api/v2/products?page={page}&per_page=50'
        try:
            r = get(url); d = r.json()
        except Exception as e:
            rep['errors'].append(f'p{page}: {e!r}'[:200])
            if len(rep['errors']) > 8: break
            page += 1; continue
        rep['pages'] += 1
        data = d.get('data') or {}
        last = int((data.get('paginator') or {}).get('last_page') or last)
        for p in data.get('products') or []:
            if p['id'] in seen:
                continue
            seen.add(p['id'])
            price = int(float(p.get('total_price') or 0))
            if not price:
                continue
            catname = (p.get('category') or {}).get('name_ru') or ''
            old = int(float(p.get('max_price') or 0)) or None
            items.append({'store': 'olcha', 'title': p.get('name_ru') or p.get('name'), 'price': price,
                          'old': old if old and old > price else None, 'cat': cat_of_name(catname), 'ocat': catname,
                          'url': f"https://olcha.uz/ru/product/view/{p.get('alias')}",
                          'stock': 'out' if p.get('out_of_stock') is True else ('ok' if (p.get('in_stock') or int(p.get('quantity') or 0) > 0) else 'out'),
                          'inst': int(float(p.get('monthly_repayment') or 0)) or None,
                          'instm': int(float((p.get('plan') or {}).get('max_period') or 0)) or None,
                          'inst0': int(float(p.get('initial_fee') or 0)) or None,
                          'img': p.get('main_image')})
        page += 1
    for it in items:
        rep['per_cat'][it['cat']] = rep['per_cat'].get(it['cat'], 0) + 1
    rep['items'] = len(items)
    rep['in_stock'] = sum(1 for i in items if i['stock'] == 'ok')
    return items, rep

# ---------- Alif Shop (Nuxt SSR category pages; robots allow /ru/categories) ----------
ALIF_RE = {'phones': r'smartfon', 'laptops': r'noutbuk', 'tablets': r'planshet', 'tv': r'televizor', 'monitors': r'monitor',
 'audio': r'naushnik|kolonk|akustik|saundbar', 'watches': r'smart-chas|umnie-chas|fitnes-braslet', 'fridges': r'holodil|morozil',
 'washers': r'stiraljn|sushiljn', 'ac': r'kondicion', 'home': r'pilesos|utyug|otparivatel',
 'kitchen': r'mikrovoln|multivar|chaynik|chaynik|elektrochay|blender|kofemash|kofevar|myasoruk|toster|mikser|sokovizh|gril|hlebopech|parovar|aerogril|frityur',
 'stoves': r'plit|duhov|varochn|vityazh|posudomo', 'climate': r'obogrev|ventilyator|vodonagrev|uvlazhn|ochistitel', 'care': r'^fen|-fen|vipryamit|trimmer|britv|epilyator',
 'printers': r'printer|mfu'}
ALIF_EXCL = r'detsk|poroshk|ctekl|uvlazhnenie-i-pitanie|distillir|vozduhoduv|sadov|gazonokos|stroiteljn|svarochn|podstavk|^avtoholod|avtoelektron|avtomobil|kompjyuteri-i-monitori|noutbuki-i-kompjyuteri|graficheskie|elektronnie-knigi|paroochist|aksessuar|chehl|zaryad|kabel|plenk|stekl|derzhatel|remesh|sumk|filjtr|zapchast|komplektu|chasti|detskie-chasi|nasadk'
def nuxt_revive(html):
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None, []
    arr = json.loads(m.group(1))
    def rev(i, depth=0):
        v = arr[i]
        if depth > 8: return None
        if isinstance(v, dict): return {k: rev(x, depth + 1) if isinstance(x, int) else x for k, x in v.items()}
        if isinstance(v, list):
            if len(v) == 2 and v[0] in ('Reactive', 'ShallowReactive', 'Ref', 'ShallowRef', 'EmptyRef'): return rev(v[1], depth)
            return [rev(x, depth + 1) if isinstance(x, int) else x for x in v]
        return v
    return rev, arr

def alif_inst(o):
    c = o.get('condition') if isinstance(o.get('condition'), dict) else {}
    try:
        d, com, pre = int(c.get('duration') or 0), float(c.get('commission') or 0), int(c.get('prepayment') or 0)
    except Exception:
        return {}
    if not d: return {}
    price = int(o['price']) // 100
    return {'inst': round(price * (1 + com / 100) / d), 'instm': d, **({'inst0': pre // 100} if pre else {})}
def alif():
    rep = {'pages': 0, 'items': 0, 'errors': [], 'per_cat': {}, 'cats': 0}
    slugs = set()
    for n in (0, 1, 2, 3):
        try:
            r = get(f'https://alifshop.uz/{n}-sitemap.xml')
            slugs |= set(re.findall(r'https://alifshop.uz/ru/categories/([a-z0-9-]+)', r.text))
        except Exception as e:
            rep['errors'].append(f'sitemap{n}: {e!r}'[:160])
    bycat = {}
    for sl in sorted(slugs):
        if re.search(ALIF_EXCL, sl): continue
        for cid, rx in ALIF_RE.items():
            if re.search(rx, sl): bycat.setdefault(cid, []).append(sl); break
    rep['cats'] = sum(map(len, bycat.values()))
    items, seen, budget = [], set(), 500
    for cid, sls in bycat.items():
        n0, cb = len(items), 30
        for sl in sls:
            for page in range(1, 40):
                if budget <= 0 or cb <= 0: break
                cb -= 1
                url = f'https://alifshop.uz/ru/categories/{sl}' + (f'?page={page}' if page > 1 else '')
                try:
                    r = get(url); budget -= 1; rep['pages'] += 1
                    rev, arr = nuxt_revive(r.text)
                except Exception as e:
                    rep['errors'].append(f'{url}: {e!r}'[:160]); break
                if not rev: break
                offs = [i for i, v in enumerate(arr) if isinstance(v, dict) and 'price' in v and 'slug' in v and ('moderated_offer_id' in v or 'product' in v)]
                n1 = len(items)
                for i in offs:
                    o = rev(i)
                    if not o or not o.get('slug') or o['slug'] in seen or not o.get('price'): continue
                    pr = o.get('product') if isinstance(o.get('product'), dict) else {}
                    name = o.get('name') or pr.get('name')
                    if not name: continue
                    img = o.get('image_path') or ((pr.get('title_image') or {}).get('sm_path') if isinstance(pr.get('title_image'), dict) else None)
                    seen.add(o['slug'])
                    old = int(o['old_price'] or 0) // 100 if o.get('old_price') else None
                    items.append({'store': 'alif', 'title': name, 'price': int(o['price']) // 100, 'old': old if old and old > int(o['price']) // 100 else None,
                                  'url': f"https://alifshop.uz/ru/moderated-offer/{o['slug']}", 'stock': 'ok' if (o.get('quantity') or 0) > 0 else 'out',
                                  'img': img, 'cat': cid, **alif_inst(o)})
                last = 1
                for v in arr:
                    if isinstance(v, dict) and 'current_page' in v and ('last_page' in v or 'n_pages' in v):
                        x = v.get('last_page', v.get('n_pages'))
                        lp = arr[x] if isinstance(x, int) else x
                        last = lp if isinstance(lp, int) else 1; break
                if page >= last or not offs or len(items) == n1: break
        rep['per_cat'][cid] = len(items) - n0
    rep['items'] = len(items); rep['budget_left'] = budget; rep['errors'] = rep['errors'][:20]
    return items, rep

# ---------- Beeline Market (SSR HTML cards) ----------
BEE = {'smartfony': 'phones', 'tablets': 'tablets', 'smart-watches': 'watches', 'laptops': 'laptops', 'headphones': 'audio',
       'smart-speakers': 'audio', 'air-purifiers-and-humidifiers': 'climate', 'heaters': 'climate', 'aerogrills-fryers': 'kitchen'}
def _devalue(arr):
    """Resolve a Nuxt 3 payload (devalue format: a flat array where values point to other indices)."""
    memo = {}
    WRAP = {'ShallowReactive', 'Reactive', 'Ref', 'ShallowRef', 'EmptyRef', 'EmptyShallowRef', 'NuxtError'}
    def r(i, depth=0):
        if not isinstance(i, int) or i < 0 or i >= len(arr) or depth > 60: return None
        if i in memo: return memo[i]
        v = arr[i]
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in WRAP:
                out = r(v[1], depth + 1) if len(v) > 1 else None
            elif v and isinstance(v[0], str) and v[0] in ('Set', 'Map', 'Date', 'BigInt', 'RegExp'):
                out = None
            else:
                out = []; memo[i] = out; out.extend(r(x, depth + 1) for x in v); return out
        elif isinstance(v, dict):
            out = {}; memo[i] = out
            for k, x in v.items(): out[k] = r(x, depth + 1)
            return out
        else:
            out = v
        memo[i] = out
        return out
    return r(0)

def beeline_rates(url):
    """Beeline shows instalment partners (Alif nasiya, TBC Nasiya...) with a mark-up per term on product pages only.
    The table is store-wide, so read it from one page: {months: lowest mark-up %}."""
    t = get(url).text
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if not m:
        scripts = re.findall(r'<script[^>]*>(\[\["ShallowReactive".*?)</script>', t, re.S)
        if not scripts: return {}
        raw = scripts[0]
    else:
        raw = m.group(1)
    root = _devalue(json.loads(raw)) or {}
    data = (root.get('data') or {}) if isinstance(root, dict) else {}
    best = {}
    for k, v in data.items():
        if not k.startswith('installments-product-') or not isinstance(v, dict): continue
        for prov in v.get('data') or []:
            for tm in (prov or {}).get('times') or []:
                try: mo, pc = int(tm.get('month')), float(tm.get('percantage'))
                except (TypeError, ValueError, AttributeError): continue
                if mo > 1 and pc >= 0 and (mo not in best or pc < best[mo]): best[mo] = pc
    return best

def beeline():
    rep = {'pages': 0, 'items': 0, 'errors': [], 'per_cat': {}}
    items, seen = [], set()
    for slug, cid in BEE.items():
        n0 = len(items)
        for page in range(1, 60):
            url = f'https://market.beeline.uz/{slug}' + (f'?page={page}' if page > 1 else '')
            try:
                r = get(url); rep['pages'] += 1
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            new = 0
            for card in r.text.split('class="product-card ')[1:]:
                m_url = re.search(r'<a href="(/[^"]+)"[^>]*class="absolute inset-0', card)
                if not m_url: continue
                u = 'https://market.beeline.uz' + m_url.group(1)
                if u in seen: continue
                # a new card counts for paging even without a price: a page full of pre-orders ("Предзаказ") is not the end
                seen.add(u); new += 1
                m_nm = re.search(r'product-card__name[^>]*>\s*([^<]+?)\s*<', card)
                m_pr = re.search(r'font-bold[^>]*>\s*([\d\s ]+?)\s*сум', card)
                if not (m_nm and m_pr): continue
                m_img = re.search(r'src="(https://[^"]+)"', card)
                import html as _h
                items.append({'store': 'beeline', 'title': re.sub(r',\s*[^,\d]+,', ',', _h.unescape(m_nm.group(1)).strip()), 'price': int(re.sub(r'\D', '', m_pr.group(1))),
                              'old': None, 'url': u, 'stock': 'ok', 'img': m_img.group(1) if m_img else None, 'cat': cid})
            if not new: break
        rep['per_cat'][cid] = rep['per_cat'].get(cid, 0) + len(items) - n0
    # instalment: one rate table for the whole store, applied to every item (shown on the site as an estimate)
    try:
        rates = beeline_rates(items[0]['url']) if items else {}
    except Exception as e:
        rates = {}; rep['errors'].append(f'rates: {e!r}'[:160])
    rep['inst_rates'] = rates
    if rates:
        for it in items:
            it['plans'] = sorted([mo, int(round(it['price'] * (1 + pc / 100) / mo))] for mo, pc in rates.items())
            it['instm'], it['inst'] = it['plans'][-1]
            it['inst_est'] = True
    rep['items'] = len(items); rep['errors'] = rep['errors'][:20]
    return items, rep

# ---------- Macbro (Shopify public products.json) ----------
def macbro():
    rep = {'pages': 0, 'items': 0, 'errors': [], 'per_cat': {}}
    items = []
    for page in range(1, 40):
        url = f'https://mcbro.uz/products.json?limit=250&page={page}'
        try:
            r = get(url); rep['pages'] += 1; prods = r.json().get('products') or []
        except Exception as e:
            rep['errors'].append(f'{url}: {e!r}'[:160]); break
        if not prods: break
        for p in prods:
            cid = cat_of_name(p.get('title', '') + ' ' + (p.get('product_type') or ''))
            img = (p.get('images') or [{}])[0].get('src')
            for v in p.get('variants') or []:
                vt = v.get('title') or ''
                title = p['title'] + ('' if vt.lower() == 'default title' else ' ' + vt.replace(' / ', ' '))
                price = int(float(v.get('price') or 0))
                if not price: continue
                cmp = int(float(v.get('compare_at_price') or 0))
                items.append({'store': 'macbro', 'title': title, 'price': price, 'old': cmp if cmp > price else None,
                              'url': f"https://mcbro.uz/products/{p['handle']}?variant={v['id']}", 'stock': 'ok' if v.get('available') else 'out',
                              'img': img, 'cat': cid})
    for it in items:
        rep['per_cat'][it['cat']] = rep['per_cat'].get(it['cat'], 0) + 1
    rep['items'] = len(items); rep['errors'] = rep['errors'][:20]
    return items, rep


# ================= stores added Nov 2026 =================
import html as _html
from concurrent.futures import ThreadPoolExecutor
CRAWL_DELAY = {'maxcom.uz': 5.0}
def sget(url, **kw):
    """get() plus the site's own Crawl-delay where it asks for one."""
    host = re.match(r'https?://(?:www\.)?([^/]+)', url).group(1)
    extra = CRAWL_DELAY.get(host, 0) - DELAY
    if extra > 0: time.sleep(extra)
    return get(url, **kw)
def num(s):
    s = re.sub(r'[^\d]', '', str(s or ''))
    return int(s) if s else 0
def _rep(): return {'pages': 0, 'items': 0, 'errors': [], 'per_cat': {}}
BUNDLE = re.compile(r'\+\s*(?:toner|тонер|запр|чехол|защитн|стекл|наушник)|тонер в комплекте', re.I)
def _fin(items, rep):
    # an offer bundled with toner/refill is not the same product as the bare model: keep it out of comparisons
    items = [it for it in items if not BUNDLE.search(it.get('title') or '')]
    for it in items: rep['per_cat'][it['cat']] = rep['per_cat'].get(it['cat'], 0) + 1
    rep['items'] = len(items); rep['errors'] = rep['errors'][:20]
    return items, rep
REL = r'smartfon|telefon|phone|noutbuk|laptop|planshet|tablet|televiz|tv|monitor|naushnik|kolonk|akustik|audio|chas|watch|holodil|morozil|stiral|sushil|kondic|pylesos|utyug|otparivat|mikrovoln|multivar|chain|chayn|blender|kofe|myasoru|toster|mikser|sokovyzh|gril|hlebopech|parovar|aerogril|plit|duhov|varochn|vytyazh|posudomo|obogrev|ventilyator|vodonagrev|uvlazhn|ochistit|fen|vypryamit|trimmer|britv|epilyat|printer|mfu|bytov|tehnik|klimat|krasot|kuhn|gadzhet|igrov|konsol|monoblok|monoblock|photo|projector|proektor'
def shopify(sid, base):
    rep, items = _rep(), []
    for page in range(1, 40):
        url = f'{base}/products.json?limit=250&page={page}'
        try:
            r = get(url); rep['pages'] += 1; prods = r.json().get('products') or []
        except Exception as e:
            rep['errors'].append(f'{url}: {e!r}'[:160]); break
        if not prods: break
        for p in prods:
            cid = cat_of_name(p.get('title', '') + ' ' + (p.get('product_type') or ''))
            img = (p.get('images') or [{}])[0].get('src')
            for v in p.get('variants') or []:
                vt = v.get('title') or ''
                title = p['title'] + ('' if vt.lower() == 'default title' else ' ' + vt.replace(' / ', ' '))
                price = int(float(v.get('price') or 0))
                if not price: continue
                cmp = int(float(v.get('compare_at_price') or 0))
                items.append({'store': sid, 'title': title, 'price': price, 'old': cmp if cmp > price else None,
                              'url': f"{base}/products/{p['handle']}?variant={v['id']}", 'stock': 'ok' if v.get('available') else 'out',
                              'img': img, 'cat': cid})
    return _fin(items, rep)
def karcher(): return shopify('karcher', 'https://karcher.uz')

def idea():
    rep, items = _rep(), []
    last = 1; page = 1
    while page <= last and page <= 120:
        url = f'https://api.idea.uz/api/v2/products?page={page}'
        try:
            d = get(url).json(); rep['pages'] += 1
        except Exception as e:
            rep['errors'].append(f'{url}: {e!r}'[:160]); break
        last = int((d.get('meta') or {}).get('last_page') or last)
        for p in d.get('data') or []:
            price = num(p.get('current_price'))
            if not price: continue
            c = p.get('category') or {}
            cname = ' '.join(filter(None, [c.get('name'), (c.get('parent') or {}).get('name')]))
            title = p.get('title_name') or p.get('name')
            cid = cat_of_name(title)
            if cid == 'other': cid = cat_of_name(cname)
            old = num(p.get('old_price'))
            ins = sorted(p.get('installment_prices') or [], key=lambda x: -int(x.get('duration') or 0))
            it = {'store': 'idea', 'title': title, 'price': price, 'old': old if old > price else None, 'url': p.get('url'),
                  'stock': 'ok' if int(p.get('in_stock') or 0) > 0 else 'out', 'img': p.get('medium_img') or p.get('img'), 'cat': cid}
            if ins and ins[0].get('price_per_month'):
                it['inst'], it['instm'] = int(ins[0]['price_per_month']), int(ins[0]['duration'])
                it['plans'] = sorted([int(x['duration']), int(x['price_per_month'])] for x in ins if x.get('price_per_month') and x.get('duration'))
            items.append(it)
        page += 1
    return _fin(items, rep)

def maxcom():
    # Nuxt site: every catalog page carries its products as data inside the HTML (__NUXT_DATA__)
    rep, items, seen = _rep(), [], set()
    try:
        r = sget('https://maxcom.uz/')
        r.encoding = 'utf-8'
        cats = sorted(set(re.findall(r'href="(/catalog/[a-z0-9\-]+)"', r.text)))
        if not cats: rep['errors'].append(f'home: {r.status_code}, no catalog links')
    except Exception as e:
        rep['errors'].append(f'home: {e!r}'[:160]); cats = []
    rep['cats'] = len(cats); budget = 250
    for c in cats:
        page = last = 1
        while page <= last and budget > 0:
            url = 'https://maxcom.uz' + c + (f'?page={page}' if page > 1 else '')
            try:
                r = sget(url); budget -= 1; rep['pages'] += 1
                r.encoding = 'utf-8'
                d = json.loads(re.search(r'id="__NUXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S).group(1))
            except Exception as e:
                rep['errors'].append(f'{url}: {r.status_code if rep["pages"] else ""} {e!r}'[:160]); break
            # the payload is a flat list; objects point to their values by index
            val = lambda o, k: d[o[k]] if isinstance(o.get(k), int) and o[k] >= 0 else None
            for o in d:
                if not isinstance(o, dict): continue
                if 'last_page' in o: last = int(val(o, 'last_page') or last)
                if not ('slug' in o and 'sku' in o and 'price' in o): continue
                slug, price, title = val(o, 'slug'), num(val(o, 'price')), (val(o, 'name') or '').strip()
                if not slug or not price or not title or slug in seen: continue
                seen.add(slug)
                old = num(val(o, 'old_price'))
                img = val(o, 'image')
                items.append({'store': 'maxcom', 'title': title, 'price': price, 'old': old if old > price else None,
                              'url': 'https://maxcom.uz/product/' + slug, 'stock': 'ok' if val(o, 'in_stock') else 'out',
                              'img': val(img, 'url') if isinstance(img, dict) else None, 'cat': cat_of_name(title)})
            page += 1
    rep['budget_left'] = budget
    return _fin(items, rep)

def woot():
    rep, items, seen = _rep(), [], set()
    try:
        h = get('https://www.woot.uz/').text
    except Exception as e:
        rep['errors'].append(f'home: {e!r}'); return _fin(items, rep)
    menu = re.findall(r'href="(https://www\.woot\.uz/[a-z0-9\-]+/)" class="ty-menu__submenu-link">\s*<(?:bdi|span)>([^<]+)<', h)
    cats = []
    for u, name in menu:
        if u not in cats and cat_of_name(name) != 'other': cats.append(u)
    rep['cats'] = len(cats); budget = 160
    for c in cats:
        for page in range(1, 25):
            if budget <= 0: break
            url = c + (f'page-{page}/' if page > 1 else '')
            try:
                r = get(url); budget -= 1; rep['pages'] += 1
                if r.status_code != 200: break
                t = r.text
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            new = 0
            for blk in t.split('ut2-gl__item')[1:]:
                m = re.search(r'<a href="(https://www\.woot\.uz/[^"]+)">\s*<img[^>]*alt="([^"]+)"', blk)
                pr = re.search(r'sec_discounted_price_\d+" class="ty-price-num">([\d\s\xa0]+)<', blk)
                if not m or not pr: continue
                u = m.group(1)
                if u in seen: continue
                seen.add(u); new += 1
                title = re.sub(r',\s*фото \d+$', '', _html.unescape(_html.unescape(m.group(2)))).strip()
                price = num(pr.group(1))
                old = re.search(r'sec_list_price_\d+" class="ty-list-price ty-nowrap">([\d\s\xa0]+)<', blk)
                img = re.search(r'src="(https://www\.woot\.uz/images/[^"]+)"', blk)
                items.append({'store': 'woot', 'title': title, 'price': price, 'old': (num(old.group(1)) if old and num(old.group(1)) > price else None),
                              'url': u, 'stock': 'out' if re.search(r'Нет в наличии|ty-qty-out-of-stock', blk) else 'ok', 'img': img.group(1) if img else None, 'cat': cat_of_name(title)})
            if not new or f'page-{page + 1}/' not in t: break
    rep['budget_left'] = budget
    return _fin(items, rep)

def avtech():
    rep, items, seen = _rep(), [], set()
    try:
        cats = [u for u in re.findall(r'<loc>\s*([^<\s]+)', get('https://avtech.uz/sitemap.xml').text) if '/catalog/' in u]
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'); cats = []
    rep['cats'] = len(cats); budget = 320
    for c in cats:
        page, last = 1, 1
        while page <= last and budget > 0:
            url = c + (f'?page={page}' if page > 1 else '')
            try:
                r = get(url); budget -= 1; rep['pages'] += 1
                if r.status_code != 200: break
                nd = re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', r.text, re.S)
                P = json.loads(nd.group(1))['props']['pageProps'].get('products') or {}
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            last = int((P.get('meta') or {}).get('last_page') or 1)
            for d in P.get('data') or []:
                sh = d.get('random_shop') or {}
                price = num(sh.get('price'))
                if not price or d.get('id') in seen: continue
                seen.add(d.get('id'))
                img = (d.get('images') or [{}])[0].get('url') if isinstance(d.get('images'), list) else None
                it = {'store': 'avtech', 'title': d.get('name'), 'price': price, 'old': None, 'url': d.get('web_url'),
                      'stock': 'ok' if num(sh.get('quantity')) > 0 else 'out', 'img': img, 'cat': cat_of_name(d.get('name'))}
                items.append(it)
            page += 1
    rep['budget_left'] = budget
    return _fin(items, rep)

def mionline():
    rep, items, seen = _rep(), [], set()
    try:
        cats = re.findall(r'<loc>\s*([^<\s]+)', get('https://mionline.uz/jetsitemap-categories-lang-ru.xml').text)
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'); cats = []
    cats = [c for c in cats if re.search(REL, c) and not re.search(r'aksessuar|chehl|zaryad|kabel|remesh|plenk|stekl|filtr|zapchast', c)]
    rep['cats'] = len(cats); budget = 200
    for c in cats:
        for page in range(1, 20):
            if budget <= 0: break
            url = c + (f'?page={page}' if page > 1 else '')
            try:
                r = get(url); budget -= 1; rep['pages'] += 1; t = r.text
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            new = 0
            for blk in t.split('product-thumb')[1:]:
                m = re.search(r'class="product-name"><a href="([^"]+)">([^<]+)</a>', blk)
                pv = re.search(r'data-price-value="(\d+(?:\.\d+)?)"(?:\s+data-special-value="(\d+(?:\.\d+)?)")?', blk)
                if not m or not pv: continue
                u = m.group(1)
                if u in seen: continue
                seen.add(u); new += 1
                base_p, sp = int(float(pv.group(1))), int(float(pv.group(2) or 0))
                price = sp if sp and sp < base_p else base_p
                img = re.search(r'<img[^>]+src="([^"]+)"', blk)
                title = _html.unescape(m.group(2)).strip()
                items.append({'store': 'mionline', 'title': title, 'price': price, 'old': base_p if price < base_p else None, 'url': u,
                              'stock': 'out' if re.search(r'Нет в наличии|Предзаказ', blk) else 'ok', 'img': img.group(1) if img else None, 'cat': cat_of_name(title)})
            if not new or f'page={page + 1}' not in t: break
    rep['budget_left'] = budget
    return _fin(items, rep)

def tezz():
    rep, items, seen = _rep(), [], set()
    try:
        h = get('https://tezz.uz/').text
    except Exception as e:
        rep['errors'].append(f'home: {e!r}'); return _fin(items, rep)
    links = sorted(set(re.findall(r'href="(/catalog/[a-z0-9\-/]+)"', h)))
    leaves = [l for l in links if not any(o != l and o.startswith(l + '/') for o in links)]
    cats = ['https://tezz.uz' + l for l in leaves if re.search(REL, l) or l.count('/') >= 3]
    rep['cats'] = len(cats); budget = 200
    for c in cats:
        for page in range(1, 30):
            if budget <= 0: break
            url = c + (f'?page={page}' if page > 1 else '')
            try:
                r = get(url); budget -= 1; rep['pages'] += 1; t = r.text
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            new = 0
            for blk in t.split('products-list__item"')[1:]:
                m = re.search(r'class="products-list__title"><a href="(/product/[^"]+)">([^<]+)</a>', blk)
                d = re.search(r"data-tobasket='([^']+)'", blk)
                if not m or not d: continue
                try:
                    pd = json.loads(_html.unescape(d.group(1)))['price']
                except Exception:
                    continue
                u = 'https://tezz.uz' + m.group(1)
                if u in seen: continue
                price = int(float(pd.get('priceWithDiscounts') or 0)) or int(float(pd.get('price') or 0))
                if not price: continue
                seen.add(u); new += 1
                base_p = int(float(pd.get('price') or 0))
                img = re.search(r'<img src="(/uploads/[^"]+)"', blk)
                title = _html.unescape(m.group(2)).strip()
                items.append({'store': 'tezz', 'title': title, 'price': price, 'old': base_p if base_p > price else None, 'url': u,
                              'stock': 'ok' if 'В наличии' in blk else 'out', 'img': 'https://tezz.uz' + img.group(1) if img else None, 'cat': cat_of_name(title)})
            if not new: break
    rep['budget_left'] = budget
    return _fin(items, rep)

def _os_products(t):
    """openshop.uz (Next.js): products live in the self.__next_f payload as React Query data objects."""
    try:
        s = ''.join(json.loads('"' + x + '"') for x in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', t))
    except Exception:
        return []
    out, dec = [], json.JSONDecoder()
    for m in re.finditer(r'\{"id":\d+,"name":', s):
        try:
            o, _ = dec.raw_decode(s, m.start())
        except Exception:
            continue
        if isinstance(o, dict) and o.get('slug') and isinstance(o.get('price'), dict):
            out.append(o)
    return out

def openshop():
    """openshop.uz: category pages; product data (name, price, old price, stock, image) from the Next.js payload."""
    rep, items, seen = _rep(), [], set()
    cats = ['11-telefonlar-va-planshetlar', '8-video-va-kompyuter-texnikalari', '4-maishiy-texnika', '3-aksessuarlar-va-gadjetlar', '56-go-zallik-va-sog-lik']
    budget = 700
    for c in cats:
        total = None
        for page in range(1, 200):
            if budget <= 0: break
            url = f'https://openshop.uz/shop/category/{c}?lang=ru' + (f'&page={page}' if page > 1 else '')
            try:
                r = get(url); budget -= 1; rep['pages'] += 1
                if r.status_code != 200: break
                t = r.text
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            if total is None:
                m = re.search(r'"numberOfItems":\s*(\d+)', t)
                total = int(m.group(1)) if m else 0
            new = 0
            for o in _os_products(t):
                u = 'https://openshop.uz/shop/product/' + o['slug']
                title = _html.unescape(o.get('name') or '').strip()
                pr = o['price']
                try: price = int(float(pr.get('total') or 0))
                except Exception: price = 0
                try: old = int(float(pr.get('old_price') or 0))
                except Exception: old = 0
                if u in seen or not title or price <= 0 or o.get('is_published') is False: continue
                if re.search(r'\bб/у\b|\bb/u\b|бывш|refurbished', title, re.I): continue
                seen.add(u); new += 1
                it = {'store': 'openshop', 'title': title, 'price': price, 'old': old if old > price else None, 'url': u,
                      'stock': 'ok' if o.get('is_stock') else 'out', 'img': o.get('thumbnail_img'), 'cat': cat_of_name(title)}
                # instalment: listing objects carry installment.by_month (Open Nasiya etc.), monthly payment per term
                best = {}
                for b in ((o.get('installment') or {}).get('by_month') or []):
                    try:
                        m, v = int(b.get('months') or 0), int(round(float(b.get('price_in_month_with_percent') or 0)))
                    except (TypeError, ValueError):
                        continue
                    if m > 0 and v > 0 and (m not in best or v < best[m]):
                        best[m] = v
                if best:
                    it['plans'] = sorted([m, v] for m, v in best.items())
                    it['instm'], it['inst'] = it['plans'][-1]
                items.append(it)
            rep['per_cat'][c] = rep['per_cat'].get(c, 0) + new
            if not new or (total and page * 24 >= total): break
    rep['budget_left'] = budget
    return _fin(items, rep)

# mionline: since Nov 2026 the whole site sits behind a Cloudflare bot challenge (403 "Just a moment..."),
# so it is switched off; mionline() stays here to re-enable if they open access or give us a feed.
# CA Store (castore.uz, Bitrix): each "product_slider-card" block carries microdata
# (name, price in UZS) and a link. robots.txt allows the catalog; paging is ?PAGEN_<n>=<page>.
CASTORE_CATS = {'phones': ['vse-smartfony'], 'laptops': ['vse-noutbuki'], 'tablets': ['planshety'], 'tv': ['vse-televizory'],
                'monitors': ['monitory'], 'audio': ['besprovodnye-tws-', 'nakladnye-i-polnorazmernye'], 'watches': ['umnye-chasy'],
                'fridges': ['kholodilniki_1', 'morozilniki'],
                'washers': ['stiralnye-mashiny'], 'ac': ['konditsionery'], 'home': ['pylesosy'], 'kitchen': ['mikrovolnovye-pechi'],
                'stoves': ['plity-elektricheskie', 'plity-gazovye', 'plity-kombinirovannye'], 'printers': ['printery-mfu']}
def castore():
    rep, items, seen = _rep(), [], set()
    base = 'https://castore.uz'
    for cid, slugs in CASTORE_CATS.items():
        for slug in slugs:
            param, last, page = None, 1, 1
            while page <= last and page <= 40:
                url = f'{base}/{slug}/' + (f'?{param}={page}' if page > 1 else '')
                try:
                    t = get(url).text; rep['pages'] += 1
                except Exception as e:
                    rep['errors'].append(f'{url}: {e!r}'[:160]); break
                if page == 1:
                    pg = re.findall(rf'href="/{re.escape(slug)}/\?(PAGEN_\d+)=(\d+)"', t)
                    if pg:
                        param = pg[0][0]; last = max(int(n) for k, n in pg if k == param)
                body = t[t.find('<body'):]
                new = 0
                for card in body.split('class="product_slider-card')[1:]:
                    m_u = re.search(r'href="(/product/[^"]+)"', card)
                    m_n = re.search(r'itemprop="name" content="([^"]+)"', card)
                    m_p = re.search(r'itemprop="price" content="(\d+)"', card)
                    if not (m_u and m_n and m_p): continue
                    u = base + m_u.group(1)
                    if u in seen: continue
                    seen.add(u); new += 1
                    title = _html.unescape(m_n.group(1)).strip()
                    price = int(m_p.group(1))
                    if not price: continue
                    c = cat_of_name(title)
                    if c == 'other': c = cid
                    # CA Store writes memory as "4+128GB" / "4GB+128GB"; the other stores (and model_key) use "4/128GB"
                    title = re.sub(r'(?<!\d)(\d{1,2})\s*(?:GB|ГБ)?\s*\+\s*(\d{2,4})\s*(GB|TB|ГБ|ТБ)', r'\1/\2\3', title, flags=re.I)
                    if c == 'phones':
                        title = re.sub(r'\s*\bSM-[A-Z0-9]+(?:/[A-Z]+)?', '', title, flags=re.I)
                    m_i = re.search(r'<img[^>]+(?:data-src|src)="([^"]+\.(?:jpe?g|png|webp)[^"]*)"', card)
                    m_o = re.search(r'ca_price_tag_old_value">\s*<b>([\d\s&nbsp;]+)</b>', card)
                    old = int(re.sub(r'\D', '', m_o.group(1))) if m_o and re.sub(r'\D', '', m_o.group(1)) else None
                    it = {'store': 'castore', 'title': title, 'price': price, 'old': old if old and old > price else None, 'url': u,
                          'stock': 'out' if 'Нет в наличии' in card else 'ok',
                          'img': (base + m_i.group(1)) if m_i and m_i.group(1).startswith('/') else (m_i.group(1) if m_i else None), 'cat': c}
                    # the card shows the store's own instalment: "Рассрочка 12 мес … 199 333 сум/мес"
                    m_m = re.search(r'ca_price_tag_term_value">\s*(\d{1,2})', card)
                    m_v = re.search(r'ca_price_tag_monthly">\s*<b>([\d\s&nbsp;]+)</b>', card)
                    if m_m and m_v:
                        v = int(re.sub(r'\D', '', m_v.group(1)) or 0)
                        if v and price * 0.9 <= v * int(m_m.group(1)) <= price * 2.5:
                            it['inst'], it['instm'] = v, int(m_m.group(1))
                            it['plans'] = [[it['instm'], v]]
                    items.append(it)
                if not new: break
                page += 1
    return _fin(items, rep)

# Diskont (diskont.uz, Next.js): product objects (name, price, stock, instalments) sit in the page's __next_f payload.
# robots.txt closes every URL with "?", so no ?page=: each category's first page plus its brand-filter pages
# (/categories/<id>/filter/brands=<brand>/, plain paths) are read; a product seen twice is kept once.
DISKONT_CATS = {'92-smartfony': 'phones', '93-noutbuki': 'laptops', '94-televizory': 'tv', '96-stiralnaya-mashina': 'washers',
                '110-poluavtomaticheskie-stiralnye-mashiny': 'washers', '97-kondicionery': 'ac', '100-holodilniki': 'fridges',
                '127-morozilnik': 'fridges', '101-pylesosy': 'home', '132-utyugi': 'home', '133-otparivateli': 'home',
                '102-mikrovolnovye-pechi': 'kitchen', '134-mini-pechi': 'kitchen', '147-elektrochajniki': 'kitchen', '136-printery': 'printers'}
def _next_f_text(t):
    out = []
    for ch in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', t, re.S):
        try: out.append(json.loads('"' + ch + '"'))
        except Exception: pass
    return ''.join(out)
def diskont():
    rep, items, seen = _rep(), [], set()
    base = 'https://diskont.uz'
    dec = json.JSONDecoder()
    for slug, cid in DISKONT_CATS.items():
        queue, done = [f'/categories/{slug}/'], set()
        while queue and len(done) < 25:
            path = queue.pop(0)
            if path in done: continue
            done.add(path)
            try:
                t = get(base + path).text; rep['pages'] += 1
            except Exception as e:
                rep['errors'].append(f'{path}: {e!r}'[:160]); continue
            if path == f'/categories/{slug}/':
                queue += sorted(set(re.findall(rf'href="(/categories/{re.escape(slug)}/filter/brands=[a-z0-9\-]+/)"', t)))
            txt = _next_f_text(t)
            for m in re.finditer(r'\{"id":\d+,"slug":"', txt):
                try: o, _ = dec.raw_decode(txt, m.start())
                except Exception: continue
                if not isinstance(o, dict) or 'current_price' not in o or not o.get('name'): continue
                u = o.get('url') or f"{base}/product/{o['id']}-{o['slug']}/"
                if u in seen: continue
                seen.add(u)
                price = int(float(o.get('current_price') or 0))
                if not price: continue
                old = int(float(o.get('old_price') or 0))
                c = cat_of_name(o['name']); c = cid if c == 'other' else c
                it = {'store': 'diskont', 'title': re.sub(r'^C(?=мартфон)', 'С', o['name'].strip()), 'price': price, 'old': old if old > price else None, 'url': u,
                      'stock': 'ok' if int(o.get('in_stock') or 0) > 0 else 'out', 'img': o.get('medium_img') or o.get('img'), 'cat': c}
                parts = o.get('installment_prices') or []
                own = next((x for x in parts if x.get('code') == 'diskont'), parts[0] if parts else None)
                plans = sorted([int(x['duration']), int(float(x['price_per_month']))] for x in (own or {}).get('prices') or []
                               if x.get('duration') and x.get('price_per_month'))
                if plans:
                    it['plans'] = plans; it['instm'], it['inst'] = plans[-1]
                items.append(it)
    return _fin(items, rep)

# iSpace (ispace.uz, Apple Premium Reseller, Nuxt): category pages with ?page=N (allowed by robots.txt); each card has
# the name, the price, the old price and "От N сумов /мес. на M мес.".
ISPACE_CATS = {'iphone': 'phones', 'ipad-pro': 'tablets', 'ipad-air': 'tablets', 'ipad-mini': 'tablets', 'ipad-10': 'tablets',
               'macbook-air': 'laptops', 'macbook-pro': 'laptops', 'macbook-neo': 'laptops', 'apple-watch': 'watches', 'airpods': 'audio'}
def ispace():
    rep, items, seen = _rep(), [], set()
    base = 'https://ispace.uz'
    n = lambda x: int(re.sub(r'\D', '', x) or 0)
    for slug, cid in ISPACE_CATS.items():
        empty = 0
        for page in range(1, 40):
            url = f'{base}/category/{slug}' + (f'?page={page}' if page > 1 else '')
            try:
                t = get(url).text; rep['pages'] += 1
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            new = 0
            for card in t.split('data-test="carousel-product"')[1:]:
                m_u = re.search(r'href="(/product/[a-z0-9\-]+)"', card)
                m_n = re.search(r'entity-card_name-text"[^>]*>([^<]+)<', card)
                m_p = re.search(r'carousel-product_price-value[^"]*"[^>]*>(?:<!--\[-->)?\s*([\d\s ]+)\s*сум', card)
                if not (m_u and m_n and m_p): continue
                u = base + m_u.group(1)
                if u in seen: continue
                seen.add(u); new += 1
                price = n(m_p.group(1))
                if not price: continue
                m_o = re.search(r'carousel-product_action-price"[^>]*>(?:<!--\[-->)?\s*([\d\s ]+)\s*сум', card)
                old = n(m_o.group(1)) if m_o else 0
                title = _html.unescape(m_n.group(1)).strip()
                m_i = re.search(r'<img[^>]+src="([^"]+)"', card)
                # pages also carry carousels of other Apple lines, so the category comes from the name, not from the page
                low = title.lower()
                c = ('phones' if low.startswith('iphone') else 'tablets' if low.startswith('ipad') else 'laptops' if low.startswith('macbook')
                     else 'watches' if 'watch' in low else 'audio' if low.startswith('airpods') else None)
                if not c: continue
                it = {'store': 'ispace', 'title': title, 'price': price, 'old': old if old > price else None, 'url': u,
                      'stock': 'ok', 'img': m_i.group(1) if m_i else None, 'cat': c}
                m_c = re.search(r'От\s*([\d\s ]+)\s*сум\w*\s*/\s*мес\.?\s*на\s*(\d{1,2})', card)
                if m_c:
                    v, mo = n(m_c.group(1)), int(m_c.group(2))
                    if v and price * 0.9 <= v * mo <= price * 2.5:
                        it['inst'], it['instm'], it['plans'] = v, mo, [[mo, v]]
                items.append(it)
            empty = 0 if new else empty + 1
            if empty >= 2: break
    return _fin(items, rep)

RADIUS_SKIP = r'podderzhan|b-u-|aksessuar|chekhol|chehol|zashchitn|steklo|plenk|kabel|zariad|zaryad|derzhatel|remesh|sumk|filtr|nasadk|avto|shina|kovrik'
def _radius_ld(t):
    i = t.find('"@type":"Product"')
    if i < 0: return None
    j = t.rfind('{', 0, i)
    while j >= 0:
        try:
            d, _ = json.JSONDecoder().raw_decode(t[j:])
            if d.get('@type') == 'Product': return d
        except Exception: pass
        j = t.rfind('{', 0, j)
    return None
def radius(limit=None):
    # radius.uz loads its catalogue in the browser (GraphQL), but each product page carries a schema.org Product
    # block with name, price and availability, and robots.txt allows /product/: list them from the sitemap
    rep, items = _rep(), []
    try:
        sm = get('https://radius.uz/sitemap-products-1.xml').text
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'[:160]); return _fin(items, rep)
    urls = [u for u in re.findall(r'<loc>(https://radius\.uz/product/[^<]+)</loc>', sm)
            if re.search(REL, u) and not re.search(RADIUS_SKIP, u)]
    rep['listed'] = len(urls)
    if limit: urls = urls[:limit]
    # the Russian page names products in Russian, as the other stores do (the Uzbek one mixes in "Aqlli soat", "Toster")
    urls = [u.replace('https://radius.uz/product/', 'https://radius.uz/ru/product/') for u in urls]
    miss = rep['skipped'] = {'no_block': 0, 'no_price': 0, 'not_tech': 0}
    for u in urls:
        try:
            r = get(u); rep['pages'] += 1
            if r.status_code != 200: continue
            t = r.text
        except Exception as e:
            rep['errors'].append(f'{u}: {e!r}'[:160]); continue
        d = _radius_ld(t)
        if not d: miss['no_block'] += 1; continue
        o = d.get('offers') or {}
        if isinstance(o, list): o = o[0] if o else {}
        try: price = int(float(o.get('price') or 0))
        except (TypeError, ValueError): price = 0
        title = _html.unescape(d.get('name') or '').strip()
        if not price or not title: miss['no_price'] += 1; continue
        c = cat_of_name(title)
        if c == 'other' and not re.search(REL, title.lower()): miss['not_tech'] += 1; continue
        img = d.get('image')
        if isinstance(img, list): img = img[0] if img else None
        m_o = re.search(r'Price__\w+">([\d\s ]+)<!-- --> <!-- -->(?:so.m|сум)</p>', t)
        old = int(re.sub(r'\D', '', m_o.group(1))) if m_o and re.sub(r'\D', '', m_o.group(1)) else None
        items.append({'store': 'radius', 'title': title, 'price': price, 'old': old if old and old > price else None,
                      'url': u, 'stock': 'ok' if 'InStock' in str(o.get('availability')) else 'out', 'img': img, 'cat': c})
    return _fin(items, rep)

# accessories that name the device they are for ("кронштейн для монитора") must not land in that device's category
ACCESSORY = re.compile(r'^(кабель|переходник|адаптер|кронштейн|крепление|держатель|подставка|чехол|сумка|рюкзак|коврик|пленка|плёнка|стекло|защитн|салфет|чистящ|фильтр|картридж|тонер|блок питания|зарядн)', re.I)
def _dev_cat(title):
    return 'other' if ACCESSORY.search(title) else cat_of_name(title)
# PC Market files every product under its own categories: those are more reliable than the title ("27″ Gaming Monitor")
PCMARKET_CATS = {'Ноутбуки': 'laptops', 'Мониторы': 'monitors', 'Телевизоры': 'tv', 'Принтеры и МФУ': 'printers',
                 'Наушники': 'audio', 'Колонки': 'audio', 'Кондиционеры': 'ac'}
def pcmarket():
    # WooCommerce's public Store API: the whole catalogue, 100 products per request
    rep, items = _rep(), []
    page, pages = 1, 1
    while page <= min(pages, 60):
        url = f'https://pcmarket.uz/wp-json/wc/store/v1/products?per_page=100&page={page}'
        try:
            r = get(url); rep['pages'] += 1
            prods = r.json()
            pages = int(r.headers.get('X-WP-TotalPages') or 1)
        except Exception as e:
            rep['errors'].append(f'{url}: {e!r}'[:160]); break
        for p in prods:
            pr = p.get('prices') or {}
            if pr.get('currency_code') != 'UZS': continue
            unit = 10 ** int(pr.get('currency_minor_unit') or 0)
            price, reg = num(pr.get('price')) // unit, num(pr.get('regular_price')) // unit
            title = _html.unescape(p.get('name') or '').strip()
            if not price or not title: continue
            img = (p.get('images') or [{}])[0].get('src')
            names = [_html.unescape(c.get('name') or '') for c in p.get('categories') or []]
            cid = next((PCMARKET_CATS[n] for n in names if n in PCMARKET_CATS), 'other')
            items.append({'store': 'pcmarket', 'title': title, 'price': price, 'old': reg if reg > price else None,
                          'url': p.get('permalink'), 'stock': 'ok' if p.get('is_in_stock') else 'out', 'img': img, 'cat': cid})
        page += 1
    return _fin(items, rep)
# one request per product, so only the kinds of devices people compare
BRANDSTORE_SLUGS = r'/productPage/(smartfon|planshet|noutbuk|monitor|televizor|smart-chasy|umnye-chasy|printer|mfu)-'
def brandstore(limit=None):
    # product pages from the sitemap (robots.txt allows /productPage/), each with a schema.org Product block
    rep, items = _rep(), []
    try:
        sm = get('https://brandstore.uz/sitemap.xml').text
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'[:160]); return _fin(items, rep)
    urls = [u for u in re.findall(r'<loc>\s*(https://brandstore\.uz/productPage/[^<\s]+)\s*</loc>', sm)
            if re.search(BRANDSTORE_SLUGS, u)]
    rep['listed'] = len(urls)
    if limit: urls = urls[::max(1, len(urls) // limit)][:limit]
    miss = rep['skipped'] = {'no_block': 0, 'no_price': 0}
    for u in urls:
        try:
            r = get(u); rep['pages'] += 1
            if r.status_code != 200: continue
        except Exception as e:
            rep['errors'].append(f'{u}: {e!r}'[:160]); continue
        d = _radius_ld(r.content.decode('utf-8', 'replace'))
        if not d: miss['no_block'] += 1; continue
        o = d.get('offers') or {}
        if isinstance(o, list): o = o[0] if o else {}
        try: price = int(float(o.get('price') or 0))
        except (TypeError, ValueError): price = 0
        title = re.sub(r'(?i)(\d\s?[tg]b)(nvme|ssd)', r'\1 \2', _html.unescape(d.get('name') or '').strip())  # "1TbNVME"
        if not price or not title or o.get('priceCurrency') != 'UZS': miss['no_price'] += 1; continue
        img = d.get('image')
        if isinstance(img, list): img = img[0] if img else None
        items.append({'store': 'brandstore', 'title': title, 'price': price, 'old': None, 'url': u,
                      'stock': 'ok' if 'InStock' in str(o.get('availability')) else 'out', 'img': img, 'cat': _dev_cat(title)})
    return _fin(items, rep)

SMARTON_SKIP = r'/p/(chehol|kabel|remeshok|sumka|ryukzak|zaschitn|steklo|plenka|filtr|schetka|salfetk|nasadk|meshok|batareyk|lampochk)'
GLOTR_CATS = {'konditsioneri': 'ac', 'televizori': 'tv', 'smartfoni': 'phones', 'noutbuki': 'laptops', 'stiralnie': 'washers',
              'morozilniki': 'fridges', 'monitori': 'monitors', 'printeri': 'printers', 'mfu': 'printers', 'kolonki': 'audio'}
def smarton(limit=None):
    # smartonshop.uz: product pages from the sitemap, each with a schema.org Product block
    rep, items = _rep(), []
    try:
        sm = get('https://smartonshop.uz/sitemap.xml').text
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'[:160]); return _fin(items, rep)
    urls = [u for u in re.findall(r'<loc>\s*(https://smartonshop\.uz/ru/p/[^<\s]+)\s*</loc>', sm) if not re.search(SMARTON_SKIP, u)]
    rep['listed'] = len(urls)
    if limit: urls = urls[::max(1, len(urls) // limit)][:limit]
    for u in urls:
        try:
            r = get(u); rep['pages'] += 1
            if r.status_code != 200: continue
        except Exception as e:
            rep['errors'].append(f'{u}: {e!r}'[:160]); continue
        d = _radius_ld(r.content.decode('utf-8', 'replace'))
        if not d: continue
        o = d.get('offers') or {}
        if isinstance(o, list): o = o[0] if o else {}
        try: price = int(float(o.get('price') or 0))
        except (TypeError, ValueError): price = 0
        title = _html.unescape(d.get('name') or '').strip()
        if not price or not title or o.get('priceCurrency') != 'UZS': continue
        img = d.get('image')
        if isinstance(img, list): img = img[0] if img else None
        items.append({'store': 'smarton', 'title': title, 'price': price, 'old': None, 'url': u,
                      'stock': 'ok' if 'InStock' in str(o.get('availability')) else 'out', 'img': img, 'cat': _dev_cat(title)})
    return _fin(items, rep)

def hofmann(limit=None):
    # hofmann.uz (the brand's own shop): product pages from the sitemap; price is in the server-rendered page
    rep, items = _rep(), []
    try:
        sm = get('https://www.hofmann.uz/sitemap-0.xml').text
    except Exception as e:
        rep['errors'].append(f'sitemap: {e!r}'[:160]); return _fin(items, rep)
    urls = re.findall(r'<loc>\s*(https://www\.hofmann\.uz/product/[^<\s]+)\s*</loc>', sm)
    rep['listed'] = len(urls)
    if limit: urls = urls[::max(1, len(urls) // limit)][:limit]
    for u in urls:
        try:
            r = get(u); rep['pages'] += 1
            if r.status_code != 200: continue
        except Exception as e:
            rep['errors'].append(f'{u}: {e!r}'[:160]); continue
        t = r.content.decode('utf-8', 'replace')
        h = re.search(r'<title>([^<|]+)', t)
        m = re.search(r'text-2xl\s*">([\d\s]+)<!-- --> <!-- -->сум<', t)
        if not h or not m or not num(m.group(1)): continue
        name = _html.unescape(h.group(1)).strip()
        cat = _dev_cat(name)
        if cat == 'other': continue  # spare parts and accessories
        img = re.search(r'og:image" content="(https://[^"]+)"', t)
        # the brand goes right before the model code, as other stores write it: it is part of the matching key
        title = name
        if 'hofmann' not in name.lower():
            code = re.search(r'\b[A-Z]{2,}\d', name)
            title = name[:code.start()] + 'Hofmann ' + name[code.start():] if code else name + ' Hofmann'
        items.append({'store': 'hofmann', 'title': title, 'price': num(m.group(1)), 'old': None, 'url': u, 'stock': 'ok',
                      'img': _html.unescape(img.group(1)) if img else None, 'cat': cat})
    return _fin(items, rep)

def _latin(t):
    # brand names typed partly or wholly with look-alike Cyrillic letters ("Мidea", "ВЕКО") would not match other stores
    t = re.sub(r'(?<![а-яё])ВЕКО(?![а-яё])', 'BEKO', t, flags=re.I)
    look = str.maketrans('АВЕКМНОРСТХаеорсх', 'ABEKMHOPCTXaeopcx')
    return re.sub(r'[A-Za-zА-Яа-яЁё]+', lambda m: m.group(0).translate(look) if re.search('[A-Za-z]', m.group(0)) else m.group(0), t)

def _glotr(sid, base, paginate):
    # a shop on the Glotr storefront engine: /categories/ -> /proposals/<category>/ cards with name, price and stock
    rep, items, seen = _rep(), [], set()
    try:
        cats = sorted(set(re.findall(r'href="(?:%s)?(/proposals/[^"?#]+-\d+/)"' % re.escape(base), get(base + '/categories/').text)))
    except Exception as e:
        rep['errors'].append(f'categories: {e!r}'[:160]); return _fin(items, rep)
    for path in cats:
        for page in range(1, 16 if paginate else 2):
            url = base + path + (f'?page={page}' if page > 1 else '')
            try:
                r = get(url); rep['pages'] += 1
                if r.status_code != 200: break
            except Exception as e:
                rep['errors'].append(f'{url}: {e!r}'[:160]); break
            t = r.content.decode('utf-8', 'replace')
            imgs = {_html.unescape(a): i for i, a in re.findall(r'data-src="(https://files\.glotr\.uz/[^"]+)"\s+alt="([^"]*)"', t)}
            new = 0
            for b in t.split('class="product-item__body"')[1:]:
                a = re.search(r'href="(/proposal/[^"]+)" class="font-medium">([^<]+)</a>', b)
                if not a or a.group(1) in seen: continue
                seen.add(a.group(1)); new += 1
                b = b[:3000]
                m = re.search(r'proposal-price[^>]*>\s*([\d\s]+)<span>сум', b)
                if not m or not num(m.group(1)): continue  # "price on request"
                name = _html.unescape(a.group(2)).strip()
                title = _latin(name)
                # the title decides; the shop's category is only a fallback (its sections are mixed)
                cat = _dev_cat(title)
                if cat == 'other' and not ACCESSORY.search(title):
                    cat = next((c for k, c in GLOTR_CATS.items() if k in path), 'other')
                if cat == 'other' and not re.search(REL, path): continue
                stock = re.search(r'text-success">\s*В наличии', b)
                items.append({'store': sid, 'title': title, 'price': num(m.group(1)), 'old': None, 'url': base + a.group(1),
                              'stock': 'ok' if stock else 'out', 'img': imgs.get(name), 'cat': cat})
            if not new: break
    return _fin(items, rep)

def hometech(): return _glotr('hometech', 'https://hometech.uz', True)
# maxcore.uz's robots.txt disallows every URL with a query string, so only the first page of each category is read
def maxcore(): return _glotr('maxcore', 'https://maxcore.uz', False)

STORES = {'texnomart': texnomart, 'olcha': olcha, 'alif': alif, 'beeline': beeline, 'macbro': macbro,
          'idea': idea, 'maxcom': maxcom, 'woot': woot, 'avtech': avtech, 'tezz': tezz, 'karcher': karcher, 'openshop': openshop, 'castore': castore, 'diskont': diskont, 'ispace': ispace, 'radius': radius, 'pcmarket': pcmarket, 'brandstore': brandstore,
          'smarton': smarton, 'hofmann': hofmann, 'hometech': hometech, 'maxcore': maxcore}

OTHER_CHUNKS = 8
def khash(k):
    h = 0
    for ch in k:
        h = (h * 31 + ord(ch)) % 1000003
    return h

# tablets: like phones, the model is its name + storage (+ cellular), not a part number; stores name the same iPad
# "iPad Air 11” M3 Wi-fi 128GB", "iPad Air 11 M3 (2025) 128GB (WiFi)" and "iPad Air 11-inch M3 Blue 128 GB Wi-Fi"
TAB_DROP = r'\b(планшет\w*|детский|apple|global|version|ru|eac|nfc|new|новый|20[12]\d|gen|generation|поколени\w*|inch|дюйм\w*|tablet|with|keyboard|клавиатур\w*)\b'
def tablet_key(title):
    t = title.lower().replace('ё', 'е')
    t = re.sub(r'wi[\s-]?fi\s*\+\s*cellular', ' cellular ', t)
    t = re.sub(r'(?<=[a-z0-9])\s*\+(?=\s|$|[^a-z0-9])', ' plus ', t)          # Galaxy Tab A11+ is not A11
    t = re.sub(r'(?<=[a-z0-9])\+(?=[a-z])', ' plus ', t)                       # "A11+LTE"
    # screen size: kept for iPads (Air 11 and Air 13 are different models), dropped elsewhere (stores add it or not)
    t = re.sub(r'(\d+)[.,](\d)\s*(?:"|”|″|\'\'|-inch|inch|дюйм)', r' sz\1d\2 ', t)
    t = re.sub(r'(\d{1,2})\s*(?:"|”|″|\'\'|-inch| inch|дюйм\w*)', r' sz\1 ', t)
    cell = bool(re.search(r'cellular|\blte\b|\b[45]g\b|\bsim\b', t))
    _, st, _, _ = storage(re.sub(r'[“”"«»(),]', ' ', t))
    if not st:
        return None
    base = re.sub(r'\(.*?\)', ' ', t)
    base = re.sub(r'\b\d{1,2}\s*/\s*\d{2,4}\s*(gb|tb|гб|тб)?|\b\d{2,4}\s*(gb|tb|гб|тб)\b|\b\d\s*(tb|тб)\b', ' ', base)
    base = re.sub(r'wi[\s-]?fi|cellular|\blte\b|\b[45]g\b|\be?sim\b', ' ', base)
    base = re.sub(TAB_DROP, ' ', base)
    base = re.sub(COLORS, ' ', base)
    base = re.sub(r'\bgalaxy\b', ' ', base)                                   # "Samsung Tab A11" = "Samsung Galaxy Tab A11"
    base = re.sub(r'[^a-z0-9. ]', ' ', base)
    base = re.sub(r'(?<!\d)\.|\.(?!\d)', ' ', base)
    ipad = 'ipad' in base
    words = [(w[2:].replace('d', '.') if ipad else '') if re.fullmatch(r'sz\d+(d\d)?', w) else w for w in base.split()]
    words = [w for w in words if w]
    if not words:
        return None
    return ' '.join(words) + f' {st}gb' + (' cell' if cell else '')

def key_for(it):
    k = _model_key_of(it)
    # second-hand and refurbished goods are never compared with new ones
    return k + ':bu' if k and USED.search(it['title']) else k

def _model_key_of(it):
    if it['cat'] == 'phones':
        k = model_key(it['title'])
        return ('phones:' + k) if k else None
    if it['cat'] == 'tablets':
        k = tablet_key(it['title'])
        if k:
            return 'tablets:' + k
    if it['cat'] == 'laptops':
        try:
            k = laptop_key(it['title'])
        except Exception:
            k = None
        if k:
            return 'laptops:' + k
    return gen_key(it['cat'], it['title'])

# ---------- cross-store merge (same model, keys differ by brand spelling / regional suffix) ----------
REGION_SFX = r'(uxuz|uxru|uxce|xuz|uz|ru)$'
CPU_RE = r'^(i[3579]\d{4,5}[a-z]*|r[3579]\d{4}[a-z]*|[3579]\d{3}[a-z]{1,2}|\d{4,5}[uhpk]x?s?|rtx\d+|gtx\d+|m[1-5](pro|max)?)$'
def _codes_of(key):
    parts = key.split(':')
    if len(parts) < 3 or parts[1] == 't': return [], ''
    return [c for c in parts[2].split('+') if c], (parts[3] if len(parts) > 3 else '')
def _lowprice(g):
    l = [o['price'] for o in g['offers'].values() if o['stock'] == 'ok'] or [o['price'] for o in g['offers'].values()]
    return min(l) if l else 0
def merge_groups(groups):
    SKIP = ('phones', 'laptops', 'other')
    keys = [k for k, g in groups.items() if g['cat'] not in SKIP and not k.endswith(':bu')]
    par = {k: k for k in keys}
    stores = {k: set(groups[k]['offers']) for k in keys}
    price = {k: _lowprice(groups[k]) for k in keys}
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb or stores[ra] & stores[rb]: return
        pa, pb = price[ra], price[rb]
        if pa and pb and min(pa, pb) < max(pa, pb) * 0.6: return
        if len(groups[ra]['offers']) < len(groups[rb]['offers']): ra, rb = rb, ra
        par[rb] = ra; stores[ra] |= stores[rb]; price[ra] = min(pa or pb, pb or pa)
    ids = {}
    for k in keys:
        codes, mem = _codes_of(k)
        if not codes: continue
        cat = groups[k]['cat']
        ids.setdefault(('A', cat, '+'.join(codes), mem), []).append(k)
        good = [c for c in codes if len(c) >= 6 and not re.match(CPU_RE, c)]
        if good:
            top = max(good, key=len)
            base = re.sub(REGION_SFX, '', top) if len(top) >= 9 else top
            ids.setdefault(('B', cat, base, mem), []).append(k)
    for ks in ids.values():
        for x in ks[1:]: union(ks[0], x)
    # prefix rule: base (>=7 chars) + 2..5 letters suffix (colour/region), same cat+mem
    byb = {}
    for (t, cat, code, mem), ks in ids.items():
        if t == 'B': byb.setdefault((cat, mem), {}).setdefault(code, []).extend(ks)
    for (cat, mem), cm in byb.items():
        allc = sorted(cm)
        for i, a in enumerate(allc):
            if len(a) < 7: continue
            for b in allc[i + 1:i + 12]:
                if not b.startswith(a): break
                if re.fullmatch(r'[a-z]{2,5}', b[len(a):]):
                    for x in cm[b]: union(cm[a][0], x)
    merged = 0
    for k in keys:
        r = find(k)
        if r == k: continue
        for sid, o in groups[k]['offers'].items():
            groups[r]['offers'].setdefault(sid, o)
        del groups[k]; merged += 1
    return merged

def merge_uncategorised(groups):
    """One store's title may not say what the device is, so its offer lands in 'other'. Join it to the categorised
    group only on an exact brand + model code + memory match, from different stores, at a similar price."""
    def ident(k, g):
        p = k.split(':')
        if len(p) < 3 or p[0] != g['cat'] or p[1] in ('t', ''): return None
        codes = [c for c in p[2].split('+') if len(c) >= 5 and re.search(r'[a-z]', c) and re.search(r'\d', c) and not re.match(CPU_RE, c)]
        return (p[1], p[2], p[3] if len(p) > 3 else '') if codes else None
    named = {}
    for k, g in groups.items():
        i = None if k.endswith(':bu') else ident(k, g)
        if i and g['cat'] not in ('other', 'phones', 'laptops'): named.setdefault(i, []).append(k)
    merged = 0
    for k in [k for k, g in groups.items() if g['cat'] == 'other' and not k.endswith(':bu')]:
        hit = named.get(ident(k, groups[k]))
        if not hit or len(hit) != 1: continue
        a, b = groups[hit[0]], groups[k]
        pa, pb = _lowprice(a), _lowprice(b)
        if set(a['offers']) & set(b['offers']) or not pa or not pb or min(pa, pb) < max(pa, pb) * 0.75: continue
        a['offers'].update(b['offers'])
        del groups[k]; merged += 1
    return merged

BRAND_ALIAS = {'mi': 'xiaomi', 'redmi': 'xiaomi', 'poco': 'xiaomi', 'konnen': 'konnen'}
def _title_words(t):
    t = unicodedata.normalize('NFKD', (t or '').lower())
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    return {BRAND_ALIAS.get(w, w) for w in re.findall(r'[a-z]+', t)}
def split_brand_conflicts(groups):
    """A group keyed by brand X must not show an offer whose title names a different known brand
    (e.g. an AUX air conditioner next to a Sitronic one with a similar code). Such offers get their own group."""
    cnt = {}
    for k in groups:
        p = k.split(':')
        if len(p) >= 3 and p[0] != 'phones' and p[1] not in ('t', ''): cnt[p[1]] = cnt.get(p[1], 0) + 1
    brands = {b for b, n in cnt.items() if n >= 3 and len(b) >= 3 and not re.match(GENERIC, b)}
    moved = 0
    for k in list(groups):
        p = k.split(':'); g = groups[k]
        if len(p) < 3 or p[0] == 'phones' or p[1] in ('t', '') or len(g['offers']) < 2: continue
        ob = {sid: _title_words(o['title']) & brands for sid, o in g['offers'].items()}
        for sid, o in list(g['offers'].items()):
            rest = set().union(*[b for s2, b in ob.items() if s2 != sid and s2 in g['offers']])
            # conflict only when both sides name a known brand and they share none
            if not ob[sid] or not rest or ob[sid] & rest: continue
            other = sorted(ob[sid])
            del g['offers'][sid]
            ng = groups.setdefault(f"{p[0]}:{other[0]}:{':'.join(p[2:])}", {'key': f"{p[0]}:{other[0]}:{':'.join(p[2:])}", 'cat': g['cat'], 'offers': {}})
            ng['offers'].setdefault(sid, o); moved += 1
    return moved

def carry_history(hist, p):
    """Keys changed: model variants are now part of them and second-hand goods are separate.
    Move each store's past prices to the new key so the price chart is not lost or mixed."""
    key, stores = p['key'], {o['store'] for o in p['offers']}
    parts = key.split(':')
    if 'bu' in parts:
        old, move = ':'.join(x for x in parts if x != 'bu'), True
    elif key not in hist and len(parts) == 3 and parts[1] == 't':
        old, move = f"{parts[0]}:t:" + ' '.join(w for w in parts[2].split() if w not in VARIANT), False
    else:
        return
    if old == key or old not in hist: return
    for day, prices in hist[old].items():
        mine = {s: v for s, v in prices.items() if s in stores}
        if mine: hist.setdefault(key, {}).setdefault(day, {}).update(mine)
        if move:
            for s in mine: del prices[s]
    hist[old] = {d: v for d, v in hist[old].items() if v}

def main():
    all_items = []
    def run(sid):
        try:
            return sid, *STORES[sid]()
        except Exception as e:
            return sid, [], {'fatal': repr(e)}
    # different hosts in parallel; each store stays sequential and polite
    with ThreadPoolExecutor(max_workers=10) as ex:
        for sid, items, rep in ex.map(run, list(STORES)):
            REPORT['stores'][sid] = rep
            all_items += items
    # a store that fails one run (site down, DNS hiccup) keeps its last good offers for up to 24 h instead of vanishing
    try:
        prev_meta = json.loads((OUT / 'v2' / 'meta.json').read_text())
    except Exception:
        prev_meta = {}
    REPORT['stale'] = {}
    for sid, rep in REPORT['stores'].items():
        if rep.get('items'):
            rep['last_ok'] = NOW.isoformat(timespec='minutes'); continue
        last = (prev_meta.get('stores', {}).get(sid) or {}).get('last_ok') or (prev_meta.get('updated') if (prev_meta.get('stores', {}).get(sid) or {}).get('ok') else None)
        if not last or NOW - dt.datetime.fromisoformat(last) > dt.timedelta(hours=24):
            continue
        n = 0
        for f in (OUT / 'v2' / 'c').glob('*.json'):
            if f.name == 'other.json': continue
            try: ps = json.loads(f.read_text())
            except Exception: continue
            for pr in ps:
                for o in pr['offers']:
                    if o.get('store') == sid:
                        it = dict(o); it['cat'] = pr['cat']; it['img'] = pr.get('img'); all_items.append(it); n += 1
        rep['last_ok'] = last; rep['stale_items'] = n; REPORT['stale'][sid] = n
    groups, unkeyed = {}, []
    # phones: same model+storage but different RAM (e.g. 4/64 vs 3/64) must not be one product.
    # If a model shows 2+ different RAM values across offers, split by RAM; offers without RAM stay separate.
    keys = [key_for(it) for it in all_items]
    def ram_of(t):
        m = re.search(r'(?<![\d.])(\d{1,2})\s*(?:gb|гб)?\s*/\s*(\d{2,4})\s*(?:gb|гб|tb|тб)?', t.lower())
        if m and int(m.group(1)) <= 24 and int(m.group(2)) >= 32: return m.group(1)
        m = re.search(r'(\d{1,2})\s*(?:gb|гб)\s*(?:ram|оперативн|ozu|озу)', t.lower())
        return m.group(1) if m else None
    rams = {}
    for it, k in zip(all_items, keys):
        if k and k.startswith('phones:'):
            r = ram_of(it['title'])
            if r: rams.setdefault(k, set()).add(r)
    split = {k for k, v in rams.items() if len(v) > 1}
    REPORT['ram_split'] = len(split)
    for i, (it, k) in enumerate(zip(all_items, keys)):
        if k in split:
            r = ram_of(it['title'])
            keys[i] = f'{k}:r{r}' if r else k
    for it, k in zip(all_items, keys):
        if not k:
            unkeyed.append(it['title']); continue
        g = groups.setdefault(k, {'key': k, 'cat': it['cat'], 'offers': {}})
        best = g['offers'].get(it['store'])
        if it['stock'] == 'ok' and (not best or best['stock'] != 'ok' or it['price'] < best['price']):
            g['offers'][it['store']] = it
        elif not best:
            g['offers'][it['store']] = it
    REPORT['merged'] = merge_groups(groups)
    REPORT['merged_uncategorised'] = merge_uncategorised(groups)
    REPORT['brand_split'] = split_brand_conflicts(groups)
    products = []
    for g in groups.values():
        offers = list(g['offers'].values())
        live = [o for o in offers if o['stock'] == 'ok']
        if not live:
            continue
        if len(live) > 1:
            hi = max(o['price'] for o in live)
            offers = [o for o in offers if o['price'] >= hi * 0.55]
        if g['cat'] == 'phones':
            name = min((cut_name(o['title']) for o in offers), key=len)
            name = pretty(re.sub(r'\s+', ' ', re.sub(COLORS, '', name, flags=re.I)))
        else:
            name = clean_name(sorted(offers, key=lambda o: (o['store'] != 'texnomart', len(o['title'])))[0]['title'])
        if 'bu' in g['key'].split(':'):
            name = USED.sub('', name).replace('()', '').strip(' ,-') + ' (B/U)'
        imgs = [o.get('img') for o in sorted(offers, key=lambda o: o['store'] != 'texnomart') if o.get('img')]
        for o in offers:
            for f in ('img', 'cat', 'ocat'):
                o.pop(f, None)
        products.append({'key': g['key'], 'cat': g['cat'], 'name': name, 'img': imgs[0] if imgs else None, 'offers': sorted(offers, key=lambda o: o['price'])})
    products.sort(key=lambda p: (-len(p['offers']), p['name']))
    V2 = OUT / 'v2'; (V2 / 'c').mkdir(parents=True, exist_ok=True); (V2 / 'h').mkdir(parents=True, exist_ok=True)
    cutoff = (NOW - dt.timedelta(days=190)).strftime('%Y-%m-%d')
    def live_of(p): return [o for o in p['offers'] if o['stock'] == 'ok']
    def gap(p):
        l = live_of(p)
        if len(l) < 2: return 0
        hi, lo = max(o['price'] for o in l), min(o['price'] for o in l)
        return hi - lo if hi - lo < hi * 0.3 else 0
    bycat = {}
    for p in products:
        bycat.setdefault(p['cat'], []).append(p)
    # old phone history migration
    oldh = json.loads((OUT / 'history.json').read_text()) if (OUT / 'history.json').exists() else {}
    cats_meta, idx = [], []
    for cid, ps in bycat.items():
        hp = V2 / 'h' / f'{cid}.json'
        hist = json.loads(hp.read_text()) if hp.exists() else {}
        if cid == 'phones' and not hist:
            hist = {'phones:' + k: v for k, v in oldh.items()}
        for p in ps:
            carry_history(hist, p)
            day = hist.setdefault(p['key'], {}).setdefault(TODAY, {})
            for o in live_of(p):
                day[o['store']] = min(o['price'], day.get(o['store'], 10**12))
        for k in list(hist):
            hist[k] = {d: v for d, v in hist[k].items() if d >= cutoff}
            if not hist[k]: del hist[k]
        hp.write_text(json.dumps(hist, ensure_ascii=False, separators=(',', ':')))
        if cid == 'other':
            for i in range(OTHER_CHUNKS):
                part = [p for p in ps if khash(p['key']) % OTHER_CHUNKS == i]
                (V2 / 'c' / f'other-{i}.json').write_text(json.dumps(part, ensure_ascii=False, separators=(',', ':')))
                (V2 / 'h' / f'other-{i}.json').write_text(json.dumps({k: v for k, v in hist.items() if khash(k) % OTHER_CHUNKS == i}, ensure_ascii=False, separators=(',', ':')))
        else:
            (V2 / 'c' / f'{cid}.json').write_text(json.dumps(ps, ensure_ascii=False, separators=(',', ':')))
        uz, ru = (CATS[cid][0], CATS[cid][1]) if cid in CATS else ("Boshqa", "Другое")
        top = max(ps, key=lambda p: (len(live_of(p)), bool(p['img'])))
        cats_meta.append({'id': cid, 'uz': uz, 'ru': ru, 'n': len(ps), 'n2': sum(1 for p in ps if len(live_of(p)) > 1), 'img': top['img']})
        for p in ps:
            l = live_of(p)
            idx.append([p['key'], p['name'], cid, min(o['price'] for o in l), len(l), gap(p)])
    order = list(CATS) + ['other']
    cats_meta.sort(key=lambda c: order.index(c['id']) if c['id'] in order else 99)
    deals = sorted([p for p in products if gap(p) > 0], key=lambda p: -gap(p))[:60]
    meta = {'updated': NOW.isoformat(timespec='minutes'),
            'stores': {s: {'items': r.get('items', 0) or r.get('stale_items', 0), 'ok': bool(r.get('items')), 'stale': bool(r.get('stale_items')), 'last_ok': r.get('last_ok')} for s, r in REPORT['stores'].items()},
            'cats': cats_meta, 'deals': deals,
            # small first-paint list in the same order the home feed uses; the full index is its own cacheable file
            'top': sorted([r for r in idx if r[4] > 1], key=lambda r: (-r[4], -r[5], r[3]))[:240]}
    (V2 / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
    (V2 / 'idx.json').write_text(json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
    # legacy phone files (old app versions)
    phones = [dict(p, key=p['key'][7:]) for p in bycat.get('phones', [])]
    (OUT / 'latest.json').write_text(json.dumps({'updated': meta['updated'], 'stores': meta['stores'], 'products': phones}, ensure_ascii=False, separators=(',', ':')))
    REPORT['products'] = len(products)
    REPORT['matched_2plus'] = sum(1 for p in products if len(live_of(p)) > 1)
    REPORT['cats'] = {c['id']: [c['n'], c['n2']] for c in cats_meta}
    REPORT['unkeyed_sample'] = unkeyed[:15]
    REPORT['keys_sample'] = {cid: [p['key'] + ' :: ' + ' | '.join(f"{o['store']} {o['price']} {o['title'][:50]}" for o in p['offers']) for p in ps if len(p['offers']) > 1][:12] for cid, ps in bycat.items()}
    (OUT / 'report.json').write_text(json.dumps(REPORT, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in REPORT.items() if k != 'keys_sample'}, ensure_ascii=False)[:3000])

if __name__ == '__main__':
    main()
