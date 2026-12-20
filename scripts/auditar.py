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
    if N['c'] and not (N.get('m') and 0 < N['m'] <= 100): errores.append(f'{k}: falta la media mundial o está fuera de rango')
    fc = N.get('fc')
    if fc is not None:
        if fc['n'] < 0 or sum(fc['reg'].values()) != fc['n']: errores.append(f'{k}: verificaciones por región no suman el total')
        for e in fc['ej']:
            if not re.match(r'^https?://', e[1] or ''): errores.append(f'{k}: verificación sin URL válida')
    if N['c'] and not N.get('rg'): avisos.append(f'{k}: sin desglose por regiones')
    old = (prev.get(k) or {}).get('c') or {}
    if old and not N['c']: errores.append(f'{k}: se perdería la cobertura que ya había')
    for a, v in N['c'].items():
        o = old.get(a)
        if o and o > 0.05 and (v / o > 20 or o / max(v, 1e-9) > 20): avisos.append(f'{k}.{a}: cambio brusco {o:.3f} -> {v:.3f}')
    if not N['c']: avisos.append(f'{k}: sin cobertura por país')
G = nar.get('_') or {}
for a, (v, n) in (G.get('pulso') or {}).items():
    if a not in ISO: errores.append(f'pulso: país desconocido {a}')
    if not (0 <= v <= 100000) or n < 0: errores.append(f'pulso {a}={v} fuera de rango')
V = G.get('verif')
if V:
    if sum(V['regiones'].values()) != V['total']: errores.append('verificaciones: las regiones no suman el total')
    if any(n > V['total'] for n in V['plataformas'].values()) or V['con_enlace'] > V['total']: errores.append('verificaciones: plataformas por encima del total')
    try:
        src = json.load(open('datos/gdelt.json')).get('_verificaciones') or {}
        if src.get('total') != V['total']: errores.append('verificaciones: el total no coincide con datos/gdelt.json')
    except Exception as e: errores.append(f'verificaciones: no se puede leer datos/gdelt.json ({e})')
else: avisos.append('sin bloque de verificaciones')
if not G.get('pulso'): avisos.append('sin pulso de desinformación')
# Historial de los datos: no se pierde ningún día y el último coincide con narrativas.json
try:
    import os
    if os.path.exists('historial.json'):
        hist = json.load(open('historial.json'))['dias']
        try: hprev = json.loads(subprocess.run(['git', 'show', 'HEAD:historial.json'], capture_output=True, text=True).stdout or '{}').get('dias') or []
        except Exception: hprev = []
        if len(hist) < len(hprev): errores.append(f'historial: se perderían días ({len(hprev)} -> {len(hist)})')
        if {d['f'] for d in hprev} - {d['f'] for d in hist}: errores.append('historial: falta algún día que ya estaba guardado')
        import datetime
        hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat()
        ult = hist[-1]['nar'] if hist and hist[-1]['f'] == hoy else {}  # solo se compara si ya está la copia de hoy
        for k, N in nar.items():
            if k == '_': continue
            if k in ult and ult[k]['k'] != sum((N.get('k') or {}).values()): errores.append(f'historial: el último día de {k} no coincide con narrativas.json')
    else: avisos.append('sin historial.json')
except Exception as e: errores.append(f'historial: no se puede leer historial.json ({e})')
print(json.dumps({'errores': errores, 'avisos': avisos}, ensure_ascii=False, indent=1))
sys.exit(1 if errores else 0)
