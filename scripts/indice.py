"""Calcula el índice de exposición desde los datos originales y escribe indice.json.
Entradas: datos/vdem_dsp_v8.csv (extracto del V-Dem Digital Society Project v8) y datos/rsf_AAAA.csv (RSF).
Uso: python3 scripts/indice.py [año_vdem] [año_rsf] [año_vdem_anterior] [año_rsf_anterior]"""
import csv, json, sys, math
rnd = lambda x: int(math.floor(x + 0.5))
import pycountry
AV, AR, AV0, AR0 = (sys.argv[1:] + ['2025', '2026', '2024', '2025'][len(sys.argv) - 1:])[:4]
FAC = {'g': ['v2smgovdom', 'v2smgovab'], 'e': ['v2smfordom', 'v2smforads'], 'p': ['v2smpardom', 'v2smpolhate', 'v2smpolsoc']}
W = {'g': .25, 'e': .20, 'p': .25, 'r': .30}
IND = [i for v in FAC.values() for i in v]
num = lambda s: float(s.replace(',', '.')) if s and s.strip() else None
vd = {}
for x in csv.DictReader(open('datos/vdem_dsp_v8.csv', encoding='utf-8')):
    vd.setdefault(x['year'], {})[x['country_text_id']] = x
def rsf(y):
    out = {}
    for x in csv.DictReader(open(f'datos/rsf_{y}.csv', encoding='utf-8-sig'), delimiter=';'):
        sc = next((x[k] for k in x if k and k.startswith('Score') and 'N-1' not in k and 'evolution' not in k), None)
        if num(sc) is not None: out[x['ISO'].strip()] = num(sc)
    return out
def ranker(vals):
    xs = sorted(vals.values()); n = len(xs)
    def p(v):  # % de países con mejor valor (valor más alto = menos desinformación / más libertad)
        below = sum(1 for y in xs if y > v); eq = sum(1 for y in xs if y == v)
        return (below + 0.5 * max(eq - 1, 0)) / (n - 1) * 100
    return p
def calc(yv, yr, band=False):
    rows = vd[yv]; R = rsf(yr)
    rk = {i: ranker({k: num(r[i]) for k, r in rows.items() if num(r[i]) is not None}) for i in IND}
    rr = ranker(R)
    ks = sorted(set(rows) | set(R)); out = {}
    for k in ks:
        r = rows.get(k, {}); d = {}; lo = {}; hi = {}; nind = 0; nr = []
        for f, inds in FAC.items():
            v = [(rk[i](num(r[i])), rk[i](num(r[i + '_codelow'])) if num(r.get(i + '_codelow')) is not None else None,
                  rk[i](num(r[i + '_codehigh'])) if num(r.get(i + '_codehigh')) is not None else None) for i in inds if num(r.get(i)) is not None]
            nind += len(v); nr += [num(r[i + '_nr']) for i in inds if num(r.get(i + '_nr')) is not None]
            if v:
                d[f] = sum(a for a, _, _ in v) / len(v)
                if all(b is not None and c is not None for _, b, c in v):
                    hi[f] = sum(b for _, b, _ in v) / len(v); lo[f] = sum(c for _, _, c in v) / len(v)
        if k in R:
            d['r'] = rr(R[k]); lo['r'] = hi['r'] = d['r']; nind += 1
        if not d: continue
        tw = sum(W[f] for f in d)
        o = {f: rnd(d[f]) for f in d}; o['_d'] = dict(d)
        o['raw'] = sum(W[f] * d[f] for f in d) / tw
        o['i'] = rnd(o['raw'])
        o['c'] = rnd(100 * nind / 8)
        if set(lo) == set(d):
            o['u'] = [rnd(sum(W[f] * lo[f] for f in d) / tw), rnd(sum(W[f] * hi[f] for f in d) / tw)]
        if nr: o['x'] = int(min(nr))
        if k in R: o['s'] = R[k]
        out[k] = o
    return out
cur = calc(AV, AR); prev = calc(AV0, AR0)

# Escala fija (anclada): cada indicador de V-Dem se compara con TODOS los países-año del panel 2000-último año,
# que es una referencia que no cambia de un año a otro; RSF ya es una escala fija de 0 a 100 (exposición = 100 - puntuación).
# Así, si todos los países empeoran, la puntuación sube aunque el orden no cambie.
import bisect, random
REF = {i: sorted(num(r[i]) for y in vd for r in vd[y].values() if num(r[i]) is not None) for i in IND}
def pfix(i, v):  # % de países-año del panel con mejor valor (menos desinformación)
    xs = REF[i]; return 100 * (len(xs) - bisect.bisect_right(xs, v)) / len(xs)
def fijo(yv, yr=None):
    rows = vd.get(yv, {}); R = rsf(yr) if yr else {}; out = {}
    for k in set(rows) | set(R):
        r = rows.get(k, {}); d = {}; nind = 0
        for f, inds in FAC.items():
            v = [pfix(i, num(r[i])) for i in inds if num(r.get(i)) is not None]
            if v: d[f] = sum(v) / len(v); nind += len(v)
        if k in R: d['r'] = 100 - R[k]; nind += 1
        if d: out[k] = (d, nind)
    return out
def total(d, w=W):
    tw = sum(w[f] for f in d); return sum(w[f] * d[f] for f in d) / tw
fx, fx0 = fijo(AV, AR), fijo(AV0, AR0)
ANIOS = sorted(vd, key=int)
hist = {y: fijo(y) for y in ANIOS}  # solo V-Dem (RSF cambió de método en 2022 y no es comparable antes)
SPECIAL = {'XKX': 'XK', 'SML': 'XS', 'PSE': 'PS', 'PSG': 'PS', 'ZZB': None, 'CTU': None}
res = {}; sk = []
for k, o in cur.items():
    if k in SPECIAL: a2 = SPECIAL[k]
    else:
        c = pycountry.countries.get(alpha_3=k); a2 = c.alpha_2 if c else None
    if not a2: sk.append(k); continue
    if a2 in res and res[a2].get('c', 0) >= o['c']: continue
    p = prev.get(k)
    o['t'] = rnd(o['raw'] - p['raw']) if p and p['c'] >= 50 and o['c'] >= 50 else None
    if k in fx:
        d, n = fx[k]; o['A'] = {f: rnd(v) for f, v in d.items()}
        if 100 * n / 8 >= 50:
            o['a'] = rnd(total(d))
            if k in fx0 and 100 * fx0[k][1] / 8 >= 50: o['a0'] = rnd(total(fx0[k][0])); o['ta'] = rnd(total(d) - total(fx0[k][0]))
    h = [rnd(total(hist[y][k][0])) if k in hist[y] and hist[y][k][1] >= 4 else None for y in ANIOS]
    if any(x is not None for x in h): o['h'] = h
    o['_k'] = k
    res[a2] = o

# Análisis de sensibilidad de los pesos: 2.000 combinaciones al azar con cada factor entre el 10 % y el 40 %
rng = random.Random(20261209); PES = []
while len(PES) < 2000:
    x = [rng.expovariate(1) for _ in range(4)]; w = [v / sum(x) for v in x]
    if all(.1 <= v <= .4 for v in w): PES.append(dict(zip('gepr', w)))
ok = [a for a, o in res.items() if o['c'] >= 50]
fac = {a: res[a]['_d'] for a in ok}  # factores sin redondear, igual que la puntuación oficial
def orden(sc):
    xs = sorted(sc.values(), reverse=True); return {a: 1 + sum(1 for y in xs if y > v) for a, v in sc.items()}
base = orden({a: total(fac[a]) for a in ok})
sims = {a: [] for a in ok}; rks = {a: [] for a in ok}; rhos = []
for w in PES:
    sc = {a: total(fac[a], w) for a in ok}; rk = orden(sc)
    for a in ok: sims[a].append(sc[a]); rks[a].append(rk[a])
    n = len(ok); rhos.append(1 - 6 * sum((rk[a] - base[a]) ** 2 for a in ok) / (n * (n * n - 1)))
q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))]
for a in ok:
    res[a]['sw'] = [rnd(q(sims[a], .05)), rnd(q(sims[a], .95))]; res[a]['sr'] = [q(rks[a], .05), q(rks[a], .95)]
KPUB = sorted(o['_k'] for o in res.values())
for o in res.values(): o.pop('_k', None); o.pop('raw', None); o.pop('_d', None)
# Media mundial en escala fija, con los mismos países todos los años para que no influya quién entra o sale del panel
fijos = [k for k in KPUB if all(k in hist[y] and hist[y][k][1] >= 4 for y in ANIOS)]  # solo países publicados en el índice
SENS = {'n': len(PES), 'min': .1, 'max': .4, 'rho5': round(q(rhos, .05), 2), 'rho50': round(q(rhos, .5), 2), 'paises': len(ok)}
ANCLA = {'anios': [int(ANIOS[0]), int(ANIOS[-1])], 'nref': len(REF['v2smgovdom']), 'hw': [rnd(sum(total(hist[y][k][0]) for k in fijos) / len(fijos)) for y in ANIOS], 'nhw': len(fijos),
         'a': rnd(sum(o['a'] for o in res.values() if 'a0' in o) / sum(1 for o in res.values() if 'a0' in o)),
         'a0': rnd(sum(o['a0'] for o in res.values() if 'a0' in o) / sum(1 for o in res.values() if 'a0' in o)),
         'peor': sum(1 for o in res.values() if o.get('ta', 0) > 0), 'mejor': sum(1 for o in res.values() if o.get('ta', 0) < 0),
         'n': sum(1 for o in res.values() if 'ta' in o), 'av': AV, 'ar': AR, 'av0': AV0, 'ar0': AR0}
json.dump(res, open('indice.json', 'w'), separators=(',', ':'))
print(len(res), 'países; sin código ISO:', sk)

# Contraste con otras fuentes (no entran en la puntuación)
def rank(v):
    s = sorted(v); return [s.index(x) + (s.count(x) - 1) / 2 for x in v]
def spearman(a, b):
    ra, rb = rank(a), rank(b); n = len(a); ma = sum(ra) / n; mb = sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)); va = sum((x - ma) ** 2 for x in ra) ** .5; vb = sum((y - mb) ** 2 for y in rb) ** .5
    return cov / (va * vb)
meta = {'sens': SENS, 'ancla': ANCLA}
for x in csv.DictReader(open('datos/fotn_2026.csv', encoding='utf-8')):
    if x['iso2'] in res: res[x['iso2']]['f'] = int(x['total'])
for x in csv.DictReader(open('datos/mli_2026.csv', encoding='utf-8')):
    if x['iso2'] in res: res[x['iso2']]['m'] = [int(x['puntuacion']), int(x['puesto'])]
for k, n in (('f', 'fotn'), ('m', 'mli')):
    pares = [(d['i'], d[k] if k == 'f' else d[k][0]) for d in res.values() if k in d and d['c'] >= 50]
    meta[n] = {'n': len(pares), 'rho': round(-spearman([p[0] for p in pares], [p[1] for p in pares]), 2)}
res['_'] = meta
json.dump(res, open('indice.json', 'w'), separators=(',', ':'))
print('contraste:', {k: meta[k] for k in ('fotn', 'mli')}); print('escala fija:', {k: v for k, v in ANCLA.items() if k != 'hw'}); print('sensibilidad:', SENS)
