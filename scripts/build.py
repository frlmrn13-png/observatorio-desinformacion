import sys, json
pass  # requiere: pip install -r requirements.txt
import pycountry
idx = open(sys.argv[1]).read().split()
paths = json.load(open(sys.argv[2]))
for c in paths['c']:
    if c['n'] == 'Kosovo': c['a'] = 'XK'
    if c['n'] == 'Somaliland': c['a'] = 'XS'
json.dump(paths, open(sys.argv[2], 'w'), separators=(',', ':'), ensure_ascii=False)
have = {c['a'] for c in paths['c']}
special = {'XKX': 'XK', 'SML': 'XS', 'PSE': 'PS'}
out = {}; skipped = []
for rec in idx:
    f = rec.split(':')
    k = f[0]
    a2 = special.get(k)
    if not a2:
        r = pycountry.countries.get(alpha_3=k)
        a2 = r.alpha_2 if r else None
    if not a2:
        skipped.append(k); continue
    n = lambda x: None if x == '' else (float(x) if '.' in x else int(x))
    out[a2] = {'i': n(f[1]), 'g': n(f[2]), 'e': n(f[3]), 'p': n(f[4]), 'r': n(f[5]), 'c': n(f[6]), 't': n(f[7]), 's': n(f[8])}
json.dump(out, open(sys.argv[3], 'w'), separators=(',', ':'))
print(len(out), 'skipped', skipped)
