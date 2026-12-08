import json, sys
pass  # requiere: pip install -r requirements.txt
import pycountry
d = json.load(open(sys.argv[1]))
sx, sy = d['transform']['scale']; tx, ty = d['transform']['translate']
TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 0
def dp(pts, t):
    if t <= 0 or len(pts) < 3: return pts
    keep = [False]*len(pts); keep[0] = keep[-1] = True
    st = [(0, len(pts)-1)]
    while st:
        a, b = st.pop(); ax, ay = pts[a]; bx, by = pts[b]
        dx, dy = bx-ax, by-ay; L = (dx*dx+dy*dy) ** .5
        best, bi = -1, -1
        for i in range(a+1, b):
            px, py = pts[i]
            d = abs(dy*(px-ax) - dx*(py-ay))/L if L else ((px-ax)**2+(py-ay)**2) ** .5
            if d > best: best, bi = d, i
        if best > t: keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]
arcs = []
for a in d['arcs']:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append([round(x*sx+tx, 3), round(y*sy+ty, 3)])
    arcs.append(dp(pts, TOL))
def arc(i): return arcs[i] if i >= 0 else arcs[~i][::-1]
def ring(idx):
    pts = []
    for i in idx:
        p = arc(i); pts.extend(p if not pts else p[1:])
    xs = [p[0] for p in pts]
    if max(xs) - min(xs) > 180:
        pts = [[x + 360 if x < 0 else x, y] for x, y in pts]
    out = [pts[0]]
    for p in pts[1:]:
        if p != out[-1]: out.append(p)
    return out
feats = []
for g in d['objects']['countries']['geometries']:
    if g['type'] is None or g.get('id') == '010': continue
    polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
    coords = [[ring(r) for r in poly] for poly in polys]
    coords = [[r for r in p if len(r) >= 4] for p in coords]
    coords = [p for p in coords if p]
    n = g['properties']['name']; i = g.get('id')
    r = pycountry.countries.get(numeric=i) if i and i.isdigit() else None
    a = r.alpha_2 if r else {'Kosovo': 'XK', 'Somaliland': 'XS'}.get(n, '')
    feats.append({'type': 'Feature', 'properties': {'a': a, 'n': n}, 'geometry': {'type': 'MultiPolygon', 'coordinates': coords}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(sys.argv[2], 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(feats))
