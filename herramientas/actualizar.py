"""Rehace en index.html lo que se deriva de la lista de precios (LISTA y MODELS):
la tabla para quien navega sin JavaScript, los datos para Google y las fechas del texto.
Uso, desde la carpeta del sitio: python3 herramientas/actualizar.py"""
import json
import re
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / 'index.html'
URL = 'https://manuel-autogenerali.github.io/autos-manuel/'


def pesos(n):
    return '$' + format(n, ',').replace(',', '.')


html = ARCHIVO.read_text(encoding='utf-8')
modelos = json.loads(re.search(r'^const MODELS=(.*?);?\s*$', html, re.M).group(1))
numero, fecha = re.search(r"const LISTA=\{numero:'(.+?)',fecha:'(.+?)'\}", html).groups()

filas = ''.join(
    f'<tr><th scope="row">Fiat {m["name"]} {v["version"]}</th>'
    f'<td>{pesos(v["price"] + v["freight"] + v["registration"])}</td></tr>'
    for m in modelos for v in m['variants'])
sin_flete = [m['name'] for m in modelos if not any(v['freight'] for v in m['variants'])]
nota = f" En {' y '.join('el ' + n for n in sin_flete)} la lista actual no cobra flete, formularios ni alistamiento, así que no figuran." if sin_flete else ''
tabla = (f'<p>Precios de referencia al {fecha}, con flete, formularios y patentamiento.{nota} Sellado y primera patente, aparte. '
         f'Consultas por WhatsApp: +54 9 11 6834-7348.</p><table class="sin-js">{filas}</table>')

html, n = re.subn(r'<noscript>(?!<style>).*?</noscript>', lambda _: f'<noscript>{tabla}</noscript>', html, flags=re.S)
assert n == 1, 'No encontré la tabla de <noscript>'
html = re.sub(r'(<span data-fecha>).*?(</span>)', rf'\g<1>{fecha}\g<2>', html)
html = re.sub(r'(<span data-lista>).*?(</span>)', rf'\g<1>{numero}\g<2>', html)

# Datos estructurados
escenas = dict(re.findall(r"^  '(.+?)':\['(.+?)'", html, re.M))
texto = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h)).strip()
preguntas = re.findall(r'<details(?: open)?><summary>(.+?)</summary><p>(.+?)</p></details>',
                      re.sub(r'(<span id="sin-flete">).*?(</span>)', lambda x: x[1] + nota + x[2], html))


def auto(m):
    totales = [v['price'] + v['freight'] + v['registration'] for v in m['variants']]
    slug = escenas.get(m['name'])
    ancla = URL + '#' + (slug or 'modelos')
    return {'@type': 'Car', 'name': 'Fiat ' + m['name'], 'url': ancla, 'brand': {'@type': 'Brand', 'name': 'Fiat'},
            'image': f'{URL}assets/escenas/{slug}.webp' if slug else m['image'],
            'itemCondition': 'https://schema.org/NewCondition',
            'offers': {'@type': 'AggregateOffer', 'url': ancla, 'priceCurrency': 'ARS', 'lowPrice': min(totales),
                       'highPrice': max(totales), 'offerCount': len(totales), 'seller': {'@id': URL + '#vendedor'}}}


datos = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'AutoDealer', '@id': URL + '#vendedor', 'name': 'Autos Transparentes, de Manuel Bossi', 'url': URL,
     'image': URL + 'assets/og.jpg', 'telephone': '+54 9 11 6834-7348',
     'parentOrganization': {'@type': 'Organization', 'name': 'AutoGenerali S.A.'},
     'address': {'@type': 'PostalAddress', 'streetAddress': 'Av. Triunvirato 3470',
                 'addressLocality': 'Ciudad Autónoma de Buenos Aires', 'addressCountry': 'AR'}},
    {'@type': 'ItemList', 'name': 'Fiat 0 km',
     'itemListElement': [{'@type': 'ListItem', 'position': i, 'item': auto(m)} for i, m in enumerate(modelos, 1)]},
    {'@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': texto(q), 'acceptedAnswer': {'@type': 'Answer', 'text': texto(a)}} for q, a in preguntas]}]}
html, n = re.subn(r'(<script type="application/ld\+json" id="datos">).*?(</script>)',
                  lambda x: x[1] + json.dumps(datos, ensure_ascii=False).replace('</', '<\\/') + x[2], html, flags=re.S)
assert n == 1, 'No encontré los datos para Google'
ARCHIVO.write_text(html, encoding='utf-8')
print(f'Lista {numero} ({fecha}): {len(modelos)} modelos, {filas.count("<tr>")} versiones')
