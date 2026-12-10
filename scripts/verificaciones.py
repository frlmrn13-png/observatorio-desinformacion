"""Verificaciones de todo el mundo a partir del feed ClaimReview que publica Google en Data Commons
(el mismo formato que usan los verificadores de la red IFCN y que alimenta Google Fact Check Tools).

Para las últimas 12 semanas cuenta:
- cuántas verificaciones tratan cada narrativa (mismas expresiones que scripts/gdelt_bruto.py, en el texto
  del bulo y en la dirección de la verificación), por región del mundo del verificador;
- en qué plataformas circulaba el contenido verificado, según los enlaces que el verificador cita;
- qué verificadores y de qué países aportan los datos.

El feed solo recoge las verificaciones que se envían a Google con su herramienta de marcado, así que es una
muestra: no son todas las verificaciones del mundo. El resultado se guarda en datos/gdelt.json, clave
'_verificaciones', para que la rutina diaria y su auditoría sigan revisando un único fichero de entrada.

Uso: python3 scripts/verificaciones.py [semanas=12]"""
import collections, csv, datetime, json, re, sys, urllib.request


SEM = int(sys.argv[1]) if len(sys.argv) > 1 else 12
FEED = 'https://storage.googleapis.com/datacommons-feeds/claimreview/latest/data.json'
OUT = 'datos/gdelt.json'

# Expresiones de cada narrativa: las mismas que en gdelt_bruto.py, para que las dos fuentes midan lo mismo
fuente = open('scripts/gdelt_bruto.py', encoding='utf-8').read()
N = eval(fuente[fuente.index('N = {'):fuente.index('NRE = ')].split('=', 1)[1], {'__builtins__': {}, 'set': set})
NRE = {k: re.compile(v[1], re.I) for k, v in N.items()}
PLAT = {'facebook': r'facebook\.com|fb\.watch|fb\.com', 'x': r'(?<![a-z0-9])(x|twitter)\.com', 'youtube': r'youtube\.com|youtu\.be',
        'tiktok': r'tiktok\.com', 'instagram': r'instagram\.com', 'telegram': r'(?<![a-z0-9])t\.me/|telegram\.(org|me)',
        'whatsapp': r'whatsapp\.com|wa\.me/'}
PRE = {k: re.compile(v, re.I) for k, v in PLAT.items()}
# Verificadores reconocidos y país que cubren. El feed admite marcado de cualquier web, así que solo se cuentan estos;
# el resto se guarda aparte ('descartadas') para revisarlo y añadirlo aquí si es un verificador.
# None = verificador sin país asignado con seguridad (cuenta en el total, región 'sin_pais').
EDITORES = {'srilanka.factcrescendo.com': 'LK', 'factcrescendo.com': 'IN', 'factly.in': 'IN', 'newsmeter.in': 'IN', 'lokmat.com': 'IN',
            'boomlive.in': 'IN', 'factnameh.com': 'IR', 'verafiles.org': 'PH', 'factrakers.org': None, 'verif.quebec': 'CA',
            'factcheck.org': 'US', 'politifact.com': 'US', 'leadstories.com': 'US', 'dw.com': 'DE', 'br.de': 'DE', 'correctiv.org': 'DE',
            'factcheck.bg': 'BG', 'arij.net': 'JO', 'maharat-news.com': 'LB', 'almushahid.net': 'YE', 'yoopyup.com': None,
            'pancarta.pe': 'PE', 'infodemia.com.sv': 'SV', 'maldita.es': 'ES', 'newtral.es': 'ES', 'efe.com': 'ES', 'afp.com': 'FR',
            'fullfact.org': 'GB', 'africacheck.org': 'ZA', 'chequeado.com': 'AR', 'aosfatos.org': 'BR', 'lupa.uol.com.br': 'BR',
            'colombiacheck.com': 'CO', 'animalpolitico.com': 'MX', 'fatabyyano.net': 'JO', 'misbar.com': None, 'tfc-taiwan.org.tw': 'TW',
            'mafindo.or.id': 'ID', 'turnbackhoax.id': 'ID', 'rappler.com': 'PH', 'teyit.org': 'TR', 'stopfake.org': 'UA', 'pesacheck.org': 'KE',
            'dubawa.org': 'NG', 'factcheck.afp.com': None, 'thequint.com': 'IN', 'vishvasnews.com': 'IN', 'newsmobile.in': 'IN'}
REG = {x['iso2']: x['region'] for x in csv.DictReader(open('datos/regiones.csv', encoding='utf-8'))}


def leer(url):
    for _ in range(4):
        try:
            with urllib.request.urlopen(url, timeout=300) as r: return r.read()
        except Exception as e:
            print('  error:', e, flush=True)
    return None


def main():
    crudo = leer(FEED)
    if not crudo:
        print('No se pudo descargar el feed ClaimReview: se mantiene el dato anterior.'); return 2
    feed = json.loads(crudo)

    def editor(url):  # (es verificador reconocido, país que cubre)
        host = re.sub(r'^https?://', '', url or '').split('/')[0].lower().removeprefix('www.')
        partes = host.split('.')
        for i in range(len(partes) - 1):
            h = '.'.join(partes[i:])
            if h in EDITORES: return True, EDITORES[h] or ''
        return False, None

    hoy = datetime.date.today(); ini = hoy - datetime.timedelta(weeks=SEM)
    tot = 0; regs = collections.Counter(); eds = collections.Counter(); edp = {}; plat = collections.Counter(); con_enlace = 0
    nar = {k: {'n': 0, 'reg': collections.Counter(), 'ej': []} for k in N}
    edn = {}; vistos = set(); desc = collections.Counter()
    for e in feed.get('dataFeedElement', []):
        for it in (e.get('item') or []):
            f = (it.get('datePublished') or '')[:10]
            try: fd = datetime.date.fromisoformat(f)
            except ValueError: continue
            if not (ini <= fd <= hoy): continue
            u = it.get('url') or ''
            if u in vistos: continue
            vistos.add(u)
            au = it.get('author') or {}; ed = au.get('url') or au.get('name') or '?'
            ok, p = editor(au.get('url') or u)
            if not ok: desc[ed] += 1; continue
            tot += 1; p = p or None; edp[ed] = p
            if au.get('name'): edn.setdefault(ed, ' '.join(au['name'].split()))
            g = REG.get(p, 'sin_pais'); regs[g] += 1; eds[ed] += 1
            texto = (it.get('claimReviewed') or '') + ' ' + re.sub(r'[-_/]', ' ', u)
            ir = it.get('itemReviewed') or {}
            apar = [a.get('url', '') for a in (ir.get('appearance') or []) if isinstance(a, dict)]
            fa = ir.get('firstAppearance')
            if isinstance(fa, dict): apar.append(fa.get('url', ''))
            apar = ' '.join(a for a in apar if a)
            if apar: con_enlace += 1
            for k, r in PRE.items():
                if r.search(apar): plat[k] += 1
            for k, r in NRE.items():
                if r.search(texto):
                    nar[k]['n'] += 1; nar[k]['reg'][g] += 1
                    if len(nar[k]['ej']) < 40: nar[k]['ej'].append([' '.join((it.get('claimReviewed') or '').split())[:220], u, au.get('name') or ed, p, f])
    if tot == 0:
        print('El feed no tiene verificaciones en el periodo: se mantiene el dato anterior.'); return 2
    for k in nar:  # ejemplos: los más recientes, de verificadores distintos
        ej = sorted(nar[k]['ej'], key=lambda x: x[4], reverse=True); sel = []; usados = set()
        for x in ej:
            if x[2] in usados or not x[0]: continue
            usados.add(x[2]); sel.append(x)
        nar[k]['ej'] = sel[:3]; nar[k]['reg'] = dict(nar[k]['reg'])
    res = {'desde': ini.isoformat(), 'hasta': hoy.isoformat(), 'fuente': FEED, 'total': tot, 'regiones': dict(regs),
           'editores': [[ed, n, edp.get(ed), edn.get(ed) or re.sub(r'^https?://(www\.)?|/$', '', ed)] for ed, n in eds.most_common()], 'plataformas': dict(plat), 'con_enlace': con_enlace, 'nar': nar,
           'descartadas': sum(desc.values()), 'descartadas_editores': [[e, n] for e, n in desc.most_common(20)]}
    try: g = json.load(open(OUT, encoding='utf-8'))
    except FileNotFoundError: g = {}
    g['_verificaciones'] = res
    json.dump(g, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(json.dumps({'total': tot, 'editores': len(eds), 'regiones': dict(regs), 'narrativas': {k: v['n'] for k, v in nar.items()}, 'plataformas': dict(plat), 'descartadas': dict(desc)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
