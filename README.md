# Observatorio de desinformación

Mapamundi interactivo que mide la exposición de cada país a la desinformación y las narrativas que más se verifican.

Es una web estática: `index.html` carga `mundo.json` (fronteras), `indice.json` (puntuaciones) y `narrativas.json`. Se despliega tal cual en Vercel, Netlify o GitHub Pages, sin compilar nada.

## Índice de exposición (0 a 100)

Cada indicador se convierte en percentil entre los países con dato (100 = el más expuesto). Se combinan cuatro factores:

| Factor | Peso | Fuente |
|---|---|---|
| Bulos del propio gobierno | 25 % | V-Dem Digital Society Project v8: `v2smgovdom`, `v2smgovab` |
| Bulos desde otros países | 20 % | V-Dem DSP: `v2smfordom`, `v2smforads` |
| Bulos de partidos y crispación | 25 % | V-Dem DSP: `v2smpardom`, `v2smpolhate`, `v2smpolsoc` |
| Falta de libertad de prensa | 30 % | Clasificación Mundial de Libertad de Prensa RSF 2026 |

Un país necesita al menos 4 de los 8 indicadores para puntuar. La variación compara con 2024 (V-Dem 2024 y RSF 2025).

## Narrativas

Salen de un sondeo de los informes mensuales de [EDMO](https://edmo.eu/) n.º 3, 4 y 5 (agosto a octubre de 2026), según su peso en las verificaciones. La cobertura por país se mide con [GDELT DOC 2.0](https://www.gdeltproject.org/) (últimos 3 meses): porcentaje de las noticias de cada país que encajan con la búsqueda, desmentidos incluidos.

## Estructura

- `index.html`: la plataforma (Leaflet 1.9.4 desde cdnjs).
- `mundo.json`, `indice.json`, `narrativas.json`: datos que carga la página.
- `datos/`: datos intermedios (`idx.txt` índice calculado, `meta2.json` narrativas del sondeo, `gdelt.json` cobertura GDELT).
- `scripts/`: conversión de fronteras (`geo.py`, Natural Earth 1:50m vía world-atlas) y montaje de datos (`build.py`, `nar.py`).

## Límites

V-Dem refleja valoraciones de expertos; aún no hay factor de bulos verificados en redes ni de alfabetización mediática; GDELT cubre mejor los países con muchos medios digitales; la mensajería cerrada queda fuera.
