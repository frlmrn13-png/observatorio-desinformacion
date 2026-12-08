import json, sys
sys.path.insert(0, '/tmp/obs/pylib')
import pycountry
d = json.load(open(sys.argv[1]))
sx, sy = d['transform']['scale']; tx, ty = d['transform']['translate']
arcs = []
for a in d['arcs']:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append([round(x*sx+tx, 2), round(y*sy+ty, 2)])
    arcs.append(pts)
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
