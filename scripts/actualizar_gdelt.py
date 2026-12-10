"""Actualiza datos/gdelt.json, el script que llama la rutina diaria.

1. Noticias: usa los ficheros en bruto de GDELT (scripts/gdelt_bruto.py), porque la API de GDELT
   (scripts/gdelt_api.py) bloquea las consultas que llegan desde la nube.
   Si no se pueden leer al menos el 80 % de los ficheros, no escribe nada y se conserva el dato anterior.
2. Verificaciones: añade la clave '_verificaciones' con el feed ClaimReview (scripts/verificaciones.py).
   Si el feed no se puede descargar, se conserva el bloque de verificaciones anterior.
Devuelve 0 si las dos partes se actualizaron y 2 si alguna conservó el dato anterior."""
import json, runpy, sys

OUT = 'datos/gdelt.json'
try: previo = json.load(open(OUT, encoding='utf-8')).get('_verificaciones')
except Exception: previo = None

codigos = []
for script, args in (('scripts/gdelt_bruto.py', ['12', '60', '4']), ('scripts/verificaciones.py', ['12'])):
    sys.argv = [script] + args
    try:
        r = runpy.run_path(script, run_name='__main__'); c = 0
    except SystemExit as e:
        c = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    codigos.append(c); print(script, '->', c, flush=True)

g = json.load(open(OUT, encoding='utf-8'))
if '_verificaciones' not in g and previo:  # el paso 1 reescribe el fichero: si el paso 2 falló, se recupera el bloque anterior
    g['_verificaciones'] = previo
    json.dump(g, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
sys.exit(0 if all(c == 0 for c in codigos) else 2)
