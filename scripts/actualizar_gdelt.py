"""Actualiza datos/gdelt.json, el script que llama la rutina diaria.

Usa los ficheros en bruto de GDELT (scripts/gdelt_bruto.py), porque la API de GDELT
(scripts/gdelt_api.py) bloquea las consultas que llegan desde la nube.
Si no se pueden leer al menos el 80 % de los ficheros, no escribe nada y se conserva el dato anterior."""
import runpy, sys
sys.argv = ['gdelt_bruto.py', '12', '60', '4']
runpy.run_path('scripts/gdelt_bruto.py', run_name='__main__')
