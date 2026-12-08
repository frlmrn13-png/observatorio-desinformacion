"""Auditor: comprueba que los datos que se van a publicar son coherentes con sus fuentes.
Sale con código 1 si algo no cuadra; en ese caso NO se debe publicar."""
import json, sys, re
import pycountry
errores, avisos = [], []
ISO = {c.alpha_2 for c in pycountry.countries} | {'XK', 'XS'}
idx = json.load(open('indice.json')); nar = json.load(open('narrativas.json')); meta = json.load(open('datos/meta2.json'))
try:
    import subprocess
    prev = json.loads(subprocess.run(['git', 'show', 'HEAD:narrativas.json'], capture_output=True, text=True).stdout or '{}')
except Exception: prev = {}
for a, d in idx.items():
    if a == '_': continue
    if a not in ISO: errores.append(f'índice: código de país desconocido {a}')
    for k in 'igepr':
        v = d.get(k)
        if v is not None and not (0 <= v <= 100): errores.append(f'índice {a}.{k}={v} fuera de 0-100')
for k, m in meta.items():
    if k not in nar: errores.append(f'narrativa {k} del sondeo no está en narrativas.json'); continue
    N = nar[k]
    if N['n'] != m['n'] or N['q'] != m['q']: errores.append(f'{k}: nombre o búsqueda distinta de la del sondeo')
    if N.get('edmo') != m.get('edmo'): errores.append(f'{k}: cifras EDMO distintas de las del sondeo')
    for a, v in N['c'].items():
        if a not in ISO: errores.append(f'{k}: país desconocido {a}')
        if not (0 <= v <= 100): errores.append(f'{k}.{a}={v} fuera de 0-100')
    for x in N['a']:
        if not re.match(r'^https?://', x['u']): errores.append(f'{k}: titular sin URL válida')
        if not x['t'].strip(): errores.append(f'{k}: titular vacío')
    old = (prev.get(k) or {}).get('c') or {}
    if old and not N['c']: errores.append(f'{k}: se perdería la cobertura que ya había')
    for a, v in N['c'].items():
        o = old.get(a)
        if o and o > 0.05 and (v / o > 20 or o / max(v, 1e-9) > 20): avisos.append(f'{k}.{a}: cambio brusco {o:.3f} -> {v:.3f}')
    if not N['c']: avisos.append(f'{k}: sin cobertura por país')
print(json.dumps({'errores': errores, 'avisos': avisos}, ensure_ascii=False, indent=1))
sys.exit(1 if errores else 0)
