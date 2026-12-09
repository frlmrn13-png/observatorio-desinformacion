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
    for k in list('igepr') + ['a', 'a0']:
        v = d.get(k)
        if v is not None and not (0 <= v <= 100): errores.append(f'índice {a}.{k}={v} fuera de 0-100')
    for k, v in (d.get('A') or {}).items():
        if not (0 <= v <= 100): errores.append(f'índice {a}.A.{k}={v} fuera de 0-100')
    for x in d.get('h') or []:
        if x is not None and not (0 <= x <= 100): errores.append(f'índice {a}: evolución fuera de 0-100')
    if 'sw' in d and not (0 <= d['sw'][0] <= d['sw'][1] <= 100): errores.append(f'índice {a}: rango de sensibilidad incoherente {d["sw"]}')
    if 'sr' in d and not (1 <= d['sr'][0] <= d['sr'][1]): errores.append(f'índice {a}: rango de puestos incoherente {d["sr"]}')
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
    REG = {'europa', 'norteamerica', 'latam', 'africa', 'asia', 'oceania'}
    for g, (v, h, n) in (N.get('rg') or {}).items():
        if g not in REG: errores.append(f'{k}: región desconocida {g}')
        if not (0 <= v <= 100) or h < 0 or n < 0: errores.append(f'{k}.{g}: desglose regional fuera de rango')
    if N['c'] and not N.get('rg'): avisos.append(f'{k}: sin desglose por regiones')
    old = (prev.get(k) or {}).get('c') or {}
    if old and not N['c']: errores.append(f'{k}: se perdería la cobertura que ya había')
    for a, v in N['c'].items():
        o = old.get(a)
        if o and o > 0.05 and (v / o > 20 or o / max(v, 1e-9) > 20): avisos.append(f'{k}.{a}: cambio brusco {o:.3f} -> {v:.3f}')
    if not N['c']: avisos.append(f'{k}: sin cobertura por país')
print(json.dumps({'errores': errores, 'avisos': avisos}, ensure_ascii=False, indent=1))
sys.exit(1 if errores else 0)
