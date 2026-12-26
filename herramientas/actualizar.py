"""Rehace todo lo que se deriva de la lista de precios de index.html (LISTA y MODELS):
la tabla para quien navega sin JavaScript, los datos para Google, las fechas del texto,
la página propia de cada modelo (/cronos/, /toro/...) y el mapa del sitio.
Uso, desde la carpeta del sitio: python3 herramientas/actualizar.py"""
import json
import re
import unicodedata
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

SITIO = Path(__file__).resolve().parent.parent
ARCHIVO = SITIO / 'index.html'
URL = 'https://manuel-autogenerali.github.io/autos-manuel/'


def pesos(n):
    return '$' + format(n, ',').replace(',', '.')


def subtotal(v):
    return v['price'] + v['freight'] + v['registration']


def guiones(s):
    s = unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


html = ARCHIVO.read_text(encoding='utf-8')
modelos = json.loads(re.search(r'^const MODELS=(.*?);?\s*$', html, re.M).group(1))
numero, fecha = re.search(r"const LISTA=\{numero:'(.+?)',fecha:'(.+?)'\}", html).groups()

filas = ''.join(
    f'<tr><th scope="row">Fiat {m["name"]} {v["version"]}</th>'
    f'<td>{pesos(subtotal(v))}</td></tr>'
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
escenas = {n: s for n, s, *_ in re.findall(r"^  '(.+?)':\['(.+?)','(#\w+)',(\d),'(.+?)','(.+?)'\]", html, re.M)}
pared = {n: r for n, *r in re.findall(r"^  '(.+?)':\['.+?','(#\w+)',(\d),'.+?','(.+?)'\]", html, re.M)}
texto = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h)).strip()
preguntas = re.findall(r'<details(?: open)?><summary>(.+?)</summary><p>(.+?)</p></details>',
                      re.sub(r'(<span id="sin-flete">).*?(</span>)', lambda x: x[1] + nota + x[2], html))


def auto(m):
    totales = [subtotal(v) for v in m['variants']]
    slug = escenas.get(m['name'])
    ancla = f'{URL}{guiones(m["name"])}/'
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
html = re.sub(r'(<nav aria-label="Precios por modelo" id="paginas">).*?(</nav>)',
              lambda x: x[1] + ''.join(f'<a href="{guiones(m["name"])}/">Fiat {m["name"]}</a>' for m in modelos) + x[2], html)
ARCHIVO.write_text(html, encoding='utf-8')

# Una página por modelo, para que Google y las redes muestren cada auto por separado
WHATSAPP = 'https://wa.me/5491168347348?text='
plantilla = Template((SITIO / 'herramientas' / 'modelo.html').read_text(encoding='utf-8'))


def ficha(m, v, destacada):
    mensaje = (f"Hola Manuel, me interesa el Fiat {m['name']} {v['version']}. Vi el subtotal de {pesos(subtotal(v))} (Lista {numero}, {fecha}), "
               'sin sellado ni primera patente. ¿Me confirmás disponibilidad y condiciones?')
    renglones = [('Vehículo', v['price']), ('Flete, formularios y alistamiento', v['freight']), ('Patentamiento', v['registration'])]
    cuenta = ''.join(f'<div><dt>{q}</dt><dd>{pesos(n)}</dd></div>' for q, n in renglones if n)
    return (f'<li><h3>{escape(v["version"])}</h3><p class="total"><span>Subtotal</span> <strong>{pesos(subtotal(v))}</strong></p><dl>{cuenta}'
            f'<div class="aparte"><dt>Sellado, aparte al retirar</dt><dd>{pesos(round(v["listPrice"] * .03))}</dd></div></dl>'
            f'<a class="btn {"senal" if destacada else "noche"}" href="{WHATSAPP}{quote(mensaje)}" target="_blank" rel="noopener noreferrer">Consultar'
            f'<span class="oculto"> por el Fiat {escape(m["name"])} {escape(v["version"])} (se abre en otra pestaña)</span></a></li>')


for m in modelos:
    slug, nombre = guiones(m['name']), 'Fiat ' + m['name']
    archivo, (color, blanco, foto) = escenas.get(m['name']), pared.get(m['name'], ('#526070', '1', '0 km'))
    versiones = sorted(m['variants'], key=subtotal)
    desde, cantidad = pesos(subtotal(versiones[0])), len(versiones)
    migas = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Fiat 0 km', 'item': URL},
        {'@type': 'ListItem', 'position': 2, 'name': nombre, 'item': f'{URL}{slug}/'}]}
    carpeta = SITIO / slug
    carpeta.mkdir(exist_ok=True)
    (carpeta / 'index.html').write_text(plantilla.substitute(
        nombre=nombre, slug=slug, url=f'{URL}{slug}/', color=color, tinta='#fff' if blanco == '1' else '#0d1219', desde=desde,
        lista=numero, fecha=fecha, titulo_versiones='La cuenta completa' if cantidad == 1 else f'Las {cantidad} versiones',
        alt=f'{nombre} {foto}',
        resumen=f'{nombre} 0 km en Buenos Aires desde {desde}. ' + ('Precio' if cantidad == 1 else f'Precio de sus {cantidad} versiones') + ' con vehículo, flete, formularios y patentamiento.'
        if versiones[0]['freight'] else f'{nombre} 0 km en Buenos Aires desde {desde}. Precio de cada versión con patentamiento. La lista actual no cobra flete ni formularios.',
        incluye='con flete, formularios y patentamiento' if versiones[0]['freight'] else 'con patentamiento',
        foto=f'../assets/portada/{archivo}' if archivo else m['image'], compartir=f'{URL}assets/compartir/{archivo}.jpg' if archivo else URL + 'assets/og.jpg',
        versiones=''.join(ficha(m, v, i == 0) for i, v in enumerate(versiones)),
        otros=''.join(f'<a href="../{guiones(o["name"])}/">{o["name"]}</a>' for o in modelos if o is not m),
        datos=json.dumps({'@context': 'https://schema.org', '@graph': [auto(m), datos['@graph'][0], migas]}, ensure_ascii=False).replace('</', '<\\/')),
        encoding='utf-8')

paginas = [URL] + [f'{URL}{guiones(m["name"])}/' for m in modelos] + [URL + 'privacidad.html']
(SITIO / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                   + ''.join(f'  <url><loc>{p}</loc></url>\n' for p in paginas) + '</urlset>\n', encoding='utf-8')

# Avisos de imágenes que falten
for m in modelos:
    n = escenas.get(m['name'])
    if not n:
        print(f'Aviso: {m["name"]} no tiene escena propia. Agregá su línea en ESCENA y corré herramientas/imagenes.py')
        continue
    for ruta in ([f'escenas/{n}{s}.webp' for s in ('', '-1100', '-768', '-480')] + [f'portada/{n}{s}.webp' for s in ('', '-movil', '-750')]
                 + [f'autos/{n}{s}.webp' for s in ('', '-200')] + [f'compartir/{n}.jpg']):
        if not (SITIO / 'assets' / ruta).exists():
            print('Falta la imagen assets/' + ruta)
print(f'Lista {numero} ({fecha}): {len(modelos)} modelos, {filas.count("<tr>")} versiones')
