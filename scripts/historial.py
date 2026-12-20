"""Historial de los datos: guarda una instantánea diaria de narrativas.json en historial.json.

Uso:
  python3 scripts/historial.py                  # añade (o sustituye) la instantánea de hoy
  python3 scripts/historial.py --reconstruir    # rehace el historial desde el registro de git
                                                # (necesita el historial completo: git fetch --unshallow)

Cada día guarda, por narrativa: noticias que encajan (k), países con muestra (p), media mundial (m),
verificaciones (fc), cuota de noticias por país (c) y noticias por país (kc). Guarda también el pulso
por país, las verificaciones por región y las ediciones del índice (V-Dem y RSF) vigentes ese día.
Solo copia cifras de narrativas.json e indice.json: no calcula ni estima nada nuevo.
"""
import json, subprocess, sys, datetime, os

SALIDA = 'historial.json'


def instantanea(nar, idx, fecha, commit=None):
    G = nar.get('_') or {}
    A = (idx.get('_') or {}).get('ancla') or {}
    d = {'f': fecha, 'periodo': G.get('periodo'), 'nar': {}}
    if commit: d['h'] = commit
    for k, N in nar.items():
        if k == '_': continue
        c = N.get('c') or {}
        kc = N.get('k') or {}
        d['nar'][k] = {
            'k': sum(kc.values()), 'p': len(c), 'm': float(N['m']) if N.get('m') else None,
            'fc': (N.get('fc') or {}).get('n'),
            'c': {a: round(v, 4) for a, v in sorted(c.items())},
            'kc': {a: kc[a] for a in sorted(kc) if a in c},
        }
    if G.get('pulso'):
        d['pulso'] = {a: v for a, v in sorted(G['pulso'].items())}
        d['pulsoM'] = float(G['pulsoM']) if G.get('pulsoM') else None
    V = G.get('verif')
    if V: d['verif'] = {'total': V.get('total'), 'regiones': V.get('regiones')}
    if A: d['idx'] = {'v': A.get('av'), 'r': A.get('ar'), 'media': A.get('a')}
    return d


def nombres(nar):
    return {k: {'n': N.get('n'), 'nE': N.get('nE')} for k, N in nar.items() if k != '_'}


def git(*a):
    return subprocess.run(['git'] + list(a), capture_output=True, text=True).stdout


def reconstruir():
    dias, ult = {}, None
    for linea in git('log', '--reverse', '--format=%H %aI', '--', 'narrativas.json').split('\n'):
        if not linea.strip(): continue
        h, fecha = linea.split()
        f = datetime.datetime.fromisoformat(fecha).astimezone(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat()
        try:
            nar = json.loads(git('show', f'{h}:narrativas.json'))
            idx = json.loads(git('show', f'{h}:indice.json'))
        except ValueError:
            continue
        if not any((N.get('c') for k, N in nar.items() if k != '_')): continue
        if sum(1 for k, N in nar.items() if k != '_' and N.get('c')) < 2: continue  # antes de tener las 7 narrativas
        dias[f] = instantanea(nar, idx, f, h[:7])
        ult = nar
    return [dias[f] for f in sorted(dias)], ult


def main():
    nar = json.load(open('narrativas.json'))
    idx = json.load(open('indice.json'))
    if '--reconstruir' in sys.argv:
        dias, _ = reconstruir()
    else:
        dias = json.load(open(SALIDA))['dias'] if os.path.exists(SALIDA) else []
        hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat()
        dias = [d for d in dias if d['f'] != hoy] + [instantanea(nar, idx, hoy)]
        dias.sort(key=lambda d: d['f'])
    out = {'_': {'actualizado': dias[-1]['f'] if dias else None, 'dias': len(dias), 'nombres': nombres(nar),
                 'nota': 'Una instantánea por día de narrativas.json e indice.json. Generado por scripts/historial.py.'},
           'dias': dias}
    with open(SALIDA, 'w') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    print(f'{SALIDA}: {len(dias)} días, de {dias[0]["f"]} a {dias[-1]["f"]}' if dias else 'sin días')


if __name__ == '__main__':
    main()
