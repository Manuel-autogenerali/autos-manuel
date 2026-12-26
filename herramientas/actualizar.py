"""Rehace en index.html lo que se deriva de la lista de precios (LISTA y MODELS):
la tabla para quien navega sin JavaScript y las fechas escritas en el texto.
Uso, desde la carpeta del sitio: python3 herramientas/actualizar.py"""
import json
import re
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / 'index.html'


def pesos(n):
    return '$' + format(n, ',').replace(',', '.')


html = ARCHIVO.read_text(encoding='utf-8')
modelos = json.loads(re.search(r'^const MODELS=(.*?);?\s*$', html, re.M).group(1))
numero, fecha = re.search(r"const LISTA=\{numero:'(.+?)',fecha:'(.+?)'\}", html).groups()

filas = ''.join(
    f'<tr><th scope="row">Fiat {m["name"]} {v["version"]}</th>'
    f'<td>{pesos(v["price"] + v["freight"] + v["registration"])}</td></tr>'
    for m in modelos for v in m['variants'])
tabla = (f'<p>Precios de referencia al {fecha}, con flete, formularios y patentamiento. Sellado y primera patente, aparte. '
         f'Consultas por WhatsApp: +54 9 11 6834-7348.</p><table class="sin-js">{filas}</table>')

html, n = re.subn(r'<noscript>(?!<style>).*?</noscript>', lambda _: f'<noscript>{tabla}</noscript>', html, flags=re.S)
assert n == 1, 'No encontré la tabla de <noscript>'
html = re.sub(r'(<span data-fecha>).*?(</span>)', rf'\g<1>{fecha}\g<2>', html)
html = re.sub(r'(<span data-lista>).*?(</span>)', rf'\g<1>{numero}\g<2>', html)
ARCHIVO.write_text(html, encoding='utf-8')
print(f'Lista {numero} ({fecha}): {len(modelos)} modelos, {filas.count("<tr>")} versiones')
