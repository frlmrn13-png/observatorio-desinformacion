import sys, json, datetime
pass  # requiere: pip install -r requirements.txt
import pycountry
FIX = {'Slovak Republic':'SK','Macedonia':'MK','North Macedonia':'MK','Bosnia-Herzegovina':'BA','South Korea':'KR','North Korea':'KP','Russia':'RU','Iran':'IR',
 'Vietnam':'VN','Syria':'SY','Taiwan':'TW','Moldova':'MD','Czech Republic':'CZ','Turkey':'TR','Bolivia':'BO','Tanzania':'TZ','Venezuela':'VE','Laos':'LA',
 'Kosovo':'XK','Serbia':'RS','Montenegro':'ME','Netherlands Antilles':'CW','Gaza':'PS','Occupied Palestinian Territory':'PS','Palestinian Territories':'PS','Ireland':'IE','Niger':'NE','Nigeria':'NG','Dominica':'DM','Dominican Republic':'DO','Guinea':'GN','Guinea-Bissau':'GW','Equatorial Guinea':'GQ','Sudan':'SD','South Sudan':'SS','Ivory Coast':'CI',"Cote d'Ivoire":'CI','Burma':'MM','Myanmar':'MM','Palestine':'PS','Gaza Strip':'PS','West Bank':'PS','Democratic Republic of the Congo':'CD',
 'Republic of the Congo':'CG','Congo':'CG','Brunei':'BN','Cape Verde':'CV','Swaziland':'SZ','Eswatini':'SZ','Micronesia':'FM','Vatican City':'VA','East Timor':'TL','Timor-Leste':'TL',
 'The Gambia':'GM','Keeling Islands':'CC','Gambia':'GM','The Bahamas':'BS','Bahamas':'BS','Hong Kong':'HK','Macau':'MO','Korea':'KR','United States':'US','United Kingdom':'GB'}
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
# Desglose por regiones del mundo (ONU M49): porcentaje de las noticias de cada región que encajan con la narrativa.
# Con los totales por país de GDELT ('_totales', 'kt') se usan todos los países; si faltan (datos antiguos),
# se reconstruyen a partir de los países con dato suficiente (total = coincidencias / porcentaje).
import csv
REG = {x['iso2']: x['region'] for x in csv.DictReader(open('datos/regiones.csv', encoding='utf-8'))}
TOT = {}
for n, v in (src.get('_totales') or {}).items():
    a = a2(n)
    if a: TOT[a] = TOT.get(a, 0) + v
for k in meta:
    d = src.get(k) or {}; hits = {}; tots = {}
    if TOT and 'kt' in d:
        for n, v in d['kt'].items():
            a = a2(n)
            if a: hits[a] = hits.get(a, 0) + v
        tots = TOT; base = 'todos'
    else:
        for a, h in (out[k]['k'] or {}).items():
            if out[k]['c'].get(a): hits[a] = h; tots[a] = h * 100 / out[k]['c'][a]
        base = 'con_dato'
    rg = {}
    for a, t in tots.items():
        g = REG.get(a)
        if not g: continue
        x = rg.setdefault(g, [0, 0, 0]); x[0] += hits.get(a, 0); x[1] += t; x[2] += 1 if hits.get(a) else 0
    out[k]['rg'] = {g: [round(100 * h / t, 4), h, n] for g, (h, t, n) in rg.items() if t >= 1000}
    out[k]['rgb'] = base
    # Media mundial: porcentaje de todas las noticias leídas que tratan la narrativa (referencia de «veces la media»)
    out[k]['m'] = round(100 * sum(hits.values()) / sum(tots.values()), 6) if tots and sum(tots.values()) else None
def fd(s): return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
ks = [k for k in out if k in src and src[k].get('from')]
fr = min(fd(src[k]['from']) for k in ks); to = max(fd(src[k]['to']) for k in ks)
M = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
f = lambda x: f'{x.day} {M[x.month-1]}'
ME = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
out['_'] = {'periodo': f'del {f(fr)} al {f(to)} de {to.year}', 'periodoE': f'{fr.day} {ME[fr.month-1]} to {to.day} {ME[to.month-1]} {to.year}', 'desde': f(fr), 'hasta': f(to)}
# Pulso: de cada 100.000 noticias de un país en el periodo, cuántas hablan de bulos o desinformación
# (sin contar las verificaciones). Solo países con al menos 1.000 noticias leídas.
PUL = {}
for n, v in (src.get('_pulso') or {}).items():
    a = a2(n)
    if a: PUL[a] = PUL.get(a, 0) + v
if PUL and TOT:
    out['_']['pulsoM'] = round(100000 * sum(PUL.values()) / sum(t for a, t in TOT.items()), 1)  # media mundial por cada 100.000
    out['_']['pulso'] = {a: [round(100000 * PUL.get(a, 0) / t), PUL.get(a, 0)] for a, t in sorted(TOT.items()) if t >= 1000}
# Verificaciones de todo el mundo (feed ClaimReview): por narrativa y resumen
V = src.get('_verificaciones')
if V:
    for k in meta:
        x = (V.get('nar') or {}).get(k) or {}
        out[k]['fc'] = {'n': x.get('n', 0), 'reg': x.get('reg', {}), 'ej': x.get('ej', [])}
    out['_']['verif'] = {kk: V.get(kk) for kk in ('desde', 'hasta', 'fuente', 'total', 'regiones', 'plataformas', 'con_enlace', 'descartadas')}
    out['_']['verif']['editores'] = V.get('editores', [])[:12]; out['_']['verif']['nEd'] = len(V.get('editores', []))
json.dump(out, open(sys.argv[3], 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(out)-1, 'narrativas; sin mapear:', sorted(miss))
