"""Descarga de GDELT la cobertura por país y titulares de cada narrativa (últimas 12 semanas).
Uso: python3 scripts/actualizar_gdelt.py [clave ...]
Respeta el límite de GDELT (1 consulta cada 5 s) y conserva el dato anterior si una descarga falla."""
import json, sys, time, urllib.parse, urllib.request, datetime
META, OUT = 'datos/meta2.json', 'datos/gdelt.json'
API = 'https://api.gdeltproject.org/api/v2/doc/doc'
meta = json.load(open(META))
try: old = json.load(open(OUT))
except FileNotFoundError: old = {}
hoy = datetime.datetime.now(datetime.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
ini = hoy - datetime.timedelta(weeks=12)
f = lambda d: d.strftime('%Y%m%d%H%M%S')
def get(params, intentos=6):
    url = API + '?' + urllib.parse.urlencode({'format': 'json', 'startdatetime': f(ini), 'enddatetime': f(hoy), **params})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'observatorio-desinformacion'}), timeout=120) as r:
                t = r.read().decode('utf-8', 'replace')
            if t.lstrip().startswith('{'): return json.loads(t)
            print('  respuesta no JSON:', t[:100], flush=True)
        except Exception as e:
            print('  error:', e, flush=True)
        time.sleep(30 * (i + 1))
    return None
claves = sys.argv[1:] or list(meta)
estado = {}
for k in claves:
    q = meta[k]['q']; print(k, flush=True)
    tl = get({'mode': 'timelinesourcecountry', 'query': q}); time.sleep(10)
    al = get({'mode': 'artlist', 'maxrecords': '25', 'sort': 'hybridrel', 'query': q}); time.sleep(10)
    if tl is None or al is None:
        estado[k] = 'fallo (se mantiene el dato anterior)'; continue
    c = {}
    for s in tl.get('timeline', []):
        v = [d['value'] for d in s.get('data', [])]
        if v: c[s['series'].replace(' Volume Intensity', '')] = sum(v) / len(v)
    a = [[x.get('title', ''), x.get('url', ''), x.get('domain', ''), x.get('sourcecountry', ''), x.get('seendate', '')[:8]] for x in al.get('articles', [])]
    old[k] = {'from': ini.strftime('%Y%m%dT%H%M%SZ'), 'to': hoy.strftime('%Y%m%dT%H%M%SZ'), 'c': c, 'w': None, 'a': a}
    estado[k] = f'ok: {len(c)} países, {len(a)} titulares'
    json.dump(old, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(old, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(estado, ensure_ascii=False, indent=1))
sys.exit(0 if all(v.startswith('ok') for v in estado.values()) else 2)
