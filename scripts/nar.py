import sys, json, datetime
pass  # requiere: pip install -r requirements.txt
import pycountry
FIX = {'Slovak Republic':'SK','Macedonia':'MK','North Macedonia':'MK','Bosnia-Herzegovina':'BA','South Korea':'KR','North Korea':'KP','Russia':'RU','Iran':'IR',
 'Vietnam':'VN','Syria':'SY','Taiwan':'TW','Moldova':'MD','Czech Republic':'CZ','Turkey':'TR','Bolivia':'BO','Tanzania':'TZ','Venezuela':'VE','Laos':'LA',
 'Kosovo':'XK','Serbia':'RS','Montenegro':'ME','Netherlands Antilles':'CW','Gaza':'PS','Occupied Palestinian Territory':'PS','Palestinian Territories':'PS','Ireland':'IE','Niger':'NE','Nigeria':'NG','Dominica':'DM','Dominican Republic':'DO','Guinea':'GN','Guinea-Bissau':'GW','Equatorial Guinea':'GQ','Sudan':'SD','South Sudan':'SS','Ivory Coast':'CI',"Cote d'Ivoire":'CI','Burma':'MM','Myanmar':'MM','Palestine':'PS','Gaza Strip':'PS','West Bank':'PS','Democratic Republic of the Congo':'CD',
 'Republic of the Congo':'CG','Congo':'CG','Brunei':'BN','Cape Verde':'CV','Swaziland':'SZ','Eswatini':'SZ','Micronesia':'FM','Vatican City':'VA','East Timor':'TL','Timor-Leste':'TL',
 'The Gambia':'GM','Gambia':'GM','The Bahamas':'BS','Bahamas':'BS','Hong Kong':'HK','Macau':'MO','Korea':'KR','United States':'US','United Kingdom':'GB'}
def a2(n):
    if n in FIX: return FIX[n]
    try: return pycountry.countries.lookup(n).alpha_2
    except LookupError: pass
    try: return pycountry.countries.search_fuzzy(n)[0].alpha_2
    except LookupError: return None
src = json.load(open(sys.argv[1])); meta = json.load(open(sys.argv[2]))
out = {}; miss = set()
for k, m in meta.items():
    d = src.get(k) or {'c': {}, 'a': [], 'w': None}
    c = {}; kk = {}
    for n, v in d['c'].items():
        a = a2(n)
        if a:
            c[a] = round(c.get(a, 0) + v, 4)
            if 'k' in d: kk[a] = kk.get(a, 0) + d['k'].get(n, 0)
        else: miss.add(n)
    vv = {}
    for n, v in (d.get('v') or {}).items():
        a = a2(n)
        if a: vv[a] = vv.get(a, 0) + v
    arts = []
    for t, u, dom, cn, dt in d['a'][:6]:
        f = datetime.date(int(dt[:4]), int(dt[4:6]), int(dt[6:8]))
        arts.append({'t': ' '.join(t.split()).replace(' ,', ',').replace(' :', ':'), 'u': u.replace(':443/', '/'), 'd': dom, 'c': a2(cn) or cn, 'f': f.strftime('%d/%m/%Y')})
    out[k] = {'n': m['n'], 'd': m['d'], 'q': m['q'], 'c': c, 'w': d.get('w'), 'a': arts, 'edmo': m.get('edmo'), 'en': m.get('edmoNota'), 'ej': m.get('ej', []), 'nE': m.get('nE'), 'dE': m.get('dE'), 'enE': m.get('enE'), 'ejE': m.get('ejE', []), 'k': kk or None, 'v': vv or None, 'fu': d.get('fuente', 'api')}
def fd(s): return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
ks = [k for k in out if k in src and src[k].get('from')]
fr = min(fd(src[k]['from']) for k in ks); to = max(fd(src[k]['to']) for k in ks)
M = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
f = lambda x: f'{x.day} {M[x.month-1]}'
ME = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
out['_'] = {'periodo': f'del {f(fr)} al {f(to)} de {to.year}', 'periodoE': f'{fr.day} {ME[fr.month-1]} to {to.day} {ME[to.month-1]} {to.year}', 'desde': f(fr), 'hasta': f(to)}
json.dump(out, open(sys.argv[3], 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(out)-1, 'narrativas; sin mapear:', sorted(miss))
