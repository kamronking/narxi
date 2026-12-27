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

