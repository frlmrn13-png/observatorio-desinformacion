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

**Sensibilidad de los pesos.** Se recalcula el índice con 2.000 combinaciones de pesos al azar (cada factor entre el 10 % y el 40 %, semilla fija). Campos: `sw` (puntuación entre los percentiles 5 y 95), `sr` (puestos) y `_.sens` (correlación de Spearman con el orden oficial). En la web se puede comparar con pesos iguales.

## Narrativas

Salen de un sondeo de los informes mensuales de [EDMO](https://edmo.eu/) n.º 3, 4 y 5 (agosto a octubre de 2026), según su peso en las verificaciones. La cobertura por país se mide con los ficheros en bruto de [GDELT GKG 2.1](https://www.gdeltproject.org/) (últimas 12 semanas): porcentaje de las noticias de cada país que encajan con la narrativa, sin contar verificadores ni desmentidos. Como la lista de narrativas sale de verificadores europeos, `scripts/nar.py` añade un desglose por regiones del mundo (`rg`, clasificación ONU M49 en `datos/regiones.csv`) con los totales por país que guarda `scripts/gdelt_bruto.py` (`_totales`, `kt`).

**Verificaciones de todo el mundo.** `scripts/verificaciones.py` lee el feed público [ClaimReview de Data Commons](https://storage.googleapis.com/datacommons-feeds/claimreview/latest/data.json) (el marcado que los verificadores envían a Google) y, para las últimas 12 semanas, cuenta las verificaciones de cada narrativa (mismas expresiones que GDELT), la región del verificador y las redes donde circulaba el contenido según los enlaces que cita. Solo cuenta los verificadores de la lista `EDITORES` del script; el resto queda en `descartadas` para revisarlo. Se guarda en `datos/gdelt.json` (`_verificaciones`) y `nar.py` lo pasa a `narrativas.json` (`fc` por narrativa y `_.verif`). Es una muestra muy concentrada en Asia; la API de Google Fact Check Tools con clave daría el archivo completo.

**Pulso.** `gdelt_bruto.py` cuenta también, por país, las noticias que hablan de bulos o desinformación sin ser verificaciones (`_pulso`). `nar.py` lo convierte en noticias por cada 100.000 (`_.pulso`, países con al menos 1.000 noticias) y la web muestra los que tienen al menos 20. Se actualiza cada día, a diferencia del índice anual.

## Historial de los datos

`historial.html` muestra cómo cambian los datos con el tiempo: noticias y países por narrativa, cuota de cada país frente a la media mundial, pulso y verificaciones día a día, y la evolución del índice de cada país de 2000 a 2025 (escala fija, campo `h` de `indice.json`). Lee `historial.json`, que guarda una copia por día de las cifras de `narrativas.json` (más las ediciones del índice vigentes). Los días posteriores a la última copia de `historial.json` la página los lee sola del registro público del repositorio (API de GitHub), porque cada actualización diaria guarda allí su `narrativas.json`; así el historial crece cada día sin tocar la rutina. Para consolidarlos en el fichero, ejecutar `python3 scripts/historial.py --reconstruir` con el historial completo de git. `auditar.py` comprueba que `historial.json` no pierde días. `python3 scripts/historial.py --reconstruir` rehace el historial desde el registro de git (necesita el historial completo).

## Estructura

- `index.html`: la plataforma (Leaflet 1.9.4 desde cdnjs).
- `mundo.json`, `indice.json`, `narrativas.json`: datos que carga la página.
- `datos/`: datos intermedios (`idx.txt` índice calculado, `meta2.json` narrativas del sondeo, `gdelt.json` cobertura GDELT).
- `scripts/indice.py`: calcula `indice.json` desde `datos/vdem_dsp_v8.csv` (extracto de V-Dem DSP v8, panel completo 2000-2025) y `datos/rsf_AAAA.csv` (RSF), con el margen de incertidumbre de V-Dem y el contraste con `datos/fotn_2026.csv` (Freedom on the Net 2026) y `datos/mli_2026.csv` (Media Literacy Index 2026), que no entran en la puntuación.
- `scripts/`: conversión de fronteras (`geo.py`, Natural Earth 1:10m vía world-atlas, simplificado) y montaje de datos (`build.py`, `nar.py`, `verificaciones.py`).

## Límites

Corregidos o en parte: índice relativo (escala fija y evolución), pesos a mano (análisis de sensibilidad y comparación con pesos iguales), mezcla de fechas (cada vista muestra las suyas y el pulso diario acompaña al índice anual), sesgo europeo de las narrativas (desglose por regiones y verificaciones de otros continentes; la lista sigue saliendo de EDMO), bulos verificados (muestra del feed ClaimReview; falta la clave de Google Fact Check Tools para el archivo completo) y cobertura frente a difusión (redes donde circulaba lo verificado).

Sin arreglo con datos públicos: V-Dem refleja valoraciones de expertos; GDELT mide cobertura en medios, no difusión, y lee mejor los países con muchos medios digitales; la mensajería cerrada (WhatsApp, Telegram), los vídeos de TikTok y muchos medios en idiomas locales quedan fuera; el Media Literacy Index solo cubre 41 países europeos y Freedom on the Net 38.

## Actualización diaria

Cada día a las 7:58 (hora de Madrid) una tarea automática:

1. `scripts/actualizar_gdelt.py` descarga de GDELT la cobertura por país, los totales, el pulso y los titulares de cada narrativa (últimas 12 semanas), y después las verificaciones del feed ClaimReview. Si alguna parte falla, conserva su dato anterior.
2. Un agente comprueba si EDMO, RSF o V-Dem han publicado datos nuevos y lo avisa para revisión humana; no los incorpora solo.
3. `scripts/nar.py` regenera `narrativas.json`, con el desglose por regiones, las verificaciones y el pulso. Cada commit diario queda como una copia más en `historial.html`.
4. `scripts/auditar.py` valida los datos (códigos de país, rangos, enlaces, que no se pierda cobertura) y un agente auditor independiente revisa el diff.
5. Solo si las dos auditorías aprueban, se hace commit en `main` y Vercel publica.

Dependencias: `pip install -r requirements.txt`.
