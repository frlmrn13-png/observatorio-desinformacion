# Observatorio de desinformación

Mapamundi interactivo que mide la exposición de cada país a la desinformación y las narrativas que más se verifican.

Es una web estática: `index.html` carga `mundo.json` (fronteras), `indice.json` (puntuaciones) y `narrativas.json`. Se despliega tal cual en Vercel, Netlify o GitHub Pages, sin compilar nada.

## Índice de exposición (0 a 100)

Cada indicador se convierte en percentil entre los países con dato (100 = el más expuesto). Se combinan cuatro factores:

| Factor | Peso | Fuente |
|---|---|---|
| Bulos del propio gobierno | 25 % | V-Dem Digital Society Project v8: `v2smgovdom`, `v2smgovab` |
| Bulos desde otros países | 20 % | V-Dem DSP: `v2smfordom`, `v2smforads` |
| Bulos de partidos y discurso de odio | 25 % | V-Dem DSP: `v2smpardom`, `v2smpolhate`, `v2smpolsoc` |
| Falta de libertad de prensa | 30 % | Clasificación Mundial de Libertad de Prensa RSF 2026 |

Un país necesita al menos 4 de los 8 indicadores para puntuar. La variación compara con 2024 (V-Dem 2024 y RSF 2025).

**Escala fija.** Además de la escala relativa (percentil entre países del mismo año), `scripts/indice.py` calcula una escala fija: cada indicador de V-Dem se compara con todos los países-año del panel 2000-2025 (referencia que no cambia) y RSF se usa como 100 − puntuación. Así, si todos los países empeoran, la nota sube. Campos en `indice.json`: `A` (factores en escala fija), `a` y `a0` (total 2025 y 2024), `ta` (cambio), `h` (evolución 2000-2025, solo V-Dem) y en `_.ancla` la media mundial.

**Sensibilidad de los pesos.** Se recalcula el índice con 2.000 combinaciones de pesos al azar (cada factor entre el 10 % y el 40 %, semilla fija). Campos: `sw` (puntuación entre los percentiles 5 y 95), `sr` (puestos) y `_.sens` (correlación de Spearman con el orden oficial). En la web se pueden elegir pesos iguales o a medida.

## Narrativas

Salen de un sondeo de los informes mensuales de [EDMO](https://edmo.eu/) n.º 3, 4 y 5 (agosto a octubre de 2026), según su peso en las verificaciones. La cobertura por país se mide con los ficheros en bruto de [GDELT GKG 2.1](https://www.gdeltproject.org/) (últimas 12 semanas): porcentaje de las noticias de cada país que encajan con la narrativa, sin contar verificadores ni desmentidos. Como la lista de narrativas sale de verificadores europeos, `scripts/nar.py` añade un desglose por regiones del mundo (`rg`, clasificación ONU M49 en `datos/regiones.csv`) con los totales por país que guarda `scripts/gdelt_bruto.py` (`_totales`, `kt`).

## Estructura

- `index.html`: la plataforma (Leaflet 1.9.4 desde cdnjs).
- `mundo.json`, `indice.json`, `narrativas.json`: datos que carga la página.
- `datos/`: datos intermedios (`idx.txt` índice calculado, `meta2.json` narrativas del sondeo, `gdelt.json` cobertura GDELT).
- `scripts/indice.py`: calcula `indice.json` desde `datos/vdem_dsp_v8.csv` (extracto de V-Dem DSP v8, panel completo 2000-2025) y `datos/rsf_AAAA.csv` (RSF), con el margen de incertidumbre de V-Dem y el contraste con `datos/fotn_2026.csv` (Freedom on the Net 2026) y `datos/mli_2026.csv` (Media Literacy Index 2026), que no entran en la puntuación.
- `scripts/`: conversión de fronteras (`geo.py`, Natural Earth 1:10m vía world-atlas, simplificado) y montaje de datos (`build.py`, `nar.py`).

## Límites

Corregidos o en parte: índice relativo (escala fija y evolución), pesos a mano (análisis de sensibilidad y comparación con pesos iguales), mezcla de fechas (cada vista muestra las suyas) y sesgo europeo de las narrativas (desglose por regiones; la lista sigue saliendo de EDMO).

Pendientes o sin arreglo con datos públicos: factor de bulos verificados (falta la clave de Google Fact Check Tools); V-Dem refleja valoraciones de expertos; GDELT mide cobertura en medios, no difusión, y lee mejor los países con muchos medios digitales; la mensajería cerrada, TikTok y muchos medios en idiomas locales quedan fuera; el Media Literacy Index solo cubre 41 países europeos y Freedom on the Net 38.

## Actualización diaria

Cada día a las 7:58 (hora de Madrid) una tarea automática:

1. `scripts/actualizar_gdelt.py` descarga de GDELT la cobertura por país, los totales por país y los titulares de cada narrativa (últimas 12 semanas). Si falla, conserva el dato anterior.
2. Un agente comprueba si EDMO, RSF o V-Dem han publicado datos nuevos y lo avisa para revisión humana; no los incorpora solo.
3. `scripts/nar.py` regenera `narrativas.json`, con el desglose por regiones.
4. `scripts/auditar.py` valida los datos (códigos de país, rangos, enlaces, que no se pierda cobertura) y un agente auditor independiente revisa el diff.
5. Solo si las dos auditorías aprueban, se hace commit en `main` y Vercel publica.

Dependencias: `pip install -r requirements.txt`.
