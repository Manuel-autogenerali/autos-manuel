"""Rehace todo lo que se deriva de la lista de precios de index.html (LISTA y MODELS):
la tabla para quien navega sin JavaScript, los datos para Google, las fechas del texto,
la página propia de cada modelo (/cronos/, /toro/...) y el mapa del sitio.
Uso, desde la carpeta del sitio: python3 herramientas/actualizar.py"""
import json
import re
import unicodedata
from datetime import date, datetime
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

SITIO = Path(__file__).resolve().parent.parent
ARCHIVO = SITIO / 'index.html'
URL = 'https://manuel-autogenerali.github.io/autos-manuel/'
WHATSAPP = 'https://wa.me/5491168347348?text='


def exigir(cumple, mensaje):
    if not cumple:
        raise SystemExit(mensaje)


def pesos(n):
    return '$' + format(n, ',').replace(',', '.')


def subtotal(v):
    return v['price'] + v['freight'] + v['registration']


def explica(v):
    """Las siglas de la versión en palabras. Es la misma regla que explica() en index.html."""
    s = v['version']
    motor = re.search(r'\b(\d\.\d)T?\b', s)
    anio = re.search(r'MY(\d\d)', s)
    turbo = re.search(r'turbo|\d\.\dT', s, re.I)
    partes = [
        ' '.join(filter(None, ['motor ' + motor[1] if motor else '', 'turbo' if turbo else '', 'híbrido' if 'hybrid' in (v.get('model', '') + s).lower() else ''])),
        'caja automática' if re.search(r'CVT|\bAT\d?\b', s, re.I) else 'caja manual' if re.search(r'\bMT\b', s, re.I) else '',
        'tracción 4x4' if re.search(r'4x4|4WD', s, re.I) else '',
        'cabina doble' if re.search(r'\bCD\b', s) else 'cabina simple' if re.search(r'\bCS\b', s) else '',
        'modelo 20' + anio[1] if anio else '',
        'color naranja, por venta directa' if 'naranja' in s.lower() else 'precio si comprás con financiación' if 'financiaci' in s.lower() else '']
    texto = ', '.join(filter(None, partes))
    return texto[:1].upper() + texto[1:]


def en_anio(v):
    return re.sub(r'MY(\d\d)', r'modelo 20\1', v['version'])


def dicho(v):
    """El nombre de la versión para los mensajes, sin el punto medio de la lista."""
    return en_anio(v).replace(' · ', ', ')


def mensaje(m, v):
    return (f"Hola Manuel, me interesa el Fiat {m['name']} {dicho(v)}. Vi el subtotal de {pesos(subtotal(v))} (Lista {numero}, {fecha}), "
            'sin sellado ni primera patente. ¿Me confirmás disponibilidad y condiciones?')


def corta(m, v):
    """El año va en la bajada; en el nombre queda solo si hace falta para distinguir dos versiones."""
    def sin_anio(x):
        return re.sub(r' · MY\d\d$', '', x['version'])
    return en_anio(v) if sum(sin_anio(x) == sin_anio(v) for x in m['variants']) > 1 else sin_anio(v)


def explica_corto(v):
    """Lo mismo, sin repetir la forma de compra que ya dice el nombre de la versión."""
    return re.sub(r', (color naranja|precio si).*$', '', explica(v))


def guiones(s):
    s = unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


html = ARCHIVO.read_text(encoding='utf-8')
hallado = re.search(r'^const MODELS\s*=\s*(\[.*\])\s*;?\s*$', html, re.M)
exigir(hallado, 'No encontré MODELS en index.html: tiene que estar en un solo renglón')
try:
    modelos = json.loads(hallado[1])
except json.JSONDecodeError as error:
    cerca = hallado[1][max(0, error.pos - 60):error.pos + 20]
    raise SystemExit(f'MODELS tiene un error de escritura (suele ser una coma de más o de menos) cerca de: …{cerca}…')
hallado = re.search(r"""const LISTA\s*=\s*\{\s*numero\s*:\s*['"](.+?)['"]\s*,\s*fecha\s*:\s*['"](.+?)['"]\s*\}""", html)
exigir(hallado, "No encontré LISTA en index.html. Tiene que quedar así: const LISTA={numero:'56',fecha:'14/12/2026'};")
numero, fecha = hallado.groups()
try:
    dia = datetime.strptime(fecha, '%d/%m/%Y').date()
except ValueError:
    raise SystemExit(f'La fecha de LISTA ({fecha}) no existe. Va como día/mes/año, por ejemplo 14/12/2026')
repetidos = {m['name'] for m in modelos if sum(guiones(o['name']) == guiones(m['name']) for o in modelos) > 1}
exigir(not repetidos, f'Hay modelos repetidos en MODELS: {", ".join(sorted(repetidos))}')
for m in modelos:
    exigir(m.get('category'), f'{m["name"]} no tiene category (Autos, SUV, Pick-ups...): sin eso no entra en ningún filtro')
    exigir(str(m.get('url', '')).startswith('https://'), f'{m["name"]} no tiene url: es la página oficial a la que lleva «Información oficial»')
    exigir(m.get('variants'), f'{m["name"]} no tiene versiones: agregale al menos una o sacá el modelo de la lista')
    nombres = [v['version'] for v in m['variants']]
    exigir(len(set(nombres)) == len(nombres), f'{m["name"]} tiene dos versiones con el mismo nombre')
    for v in m['variants']:
        malos = [k for k in ('price', 'freight', 'registration', 'listPrice') if not isinstance(v.get(k), int) or v[k] < 0 or (v[k] == 0 and k != 'freight')]
        exigir(not malos, f'Revisá {", ".join(malos)} en {m["name"]} {v["version"]}: tiene que ser un número entero mayor que cero')
        # Un cero de más o de menos se nota acá, antes de publicar
        exigir(v['price'] <= v['listPrice'], f'{m["name"]} {v["version"]}: el precio ({pesos(v["price"])}) es mayor que el de lista ({pesos(v["listPrice"])}). Revisá los dos')
        exigir(v['price'] >= v['listPrice'] * .4 and v['freight'] <= v['listPrice'] * .15 and v['registration'] <= v['listPrice'] * .05,
               f'{m["name"]} {v["version"]}: algún importe no guarda proporción con el precio de lista ({pesos(v["listPrice"])}). Revisá si sobra o falta un cero')

filas = ''.join(
    f'<tr><th scope="row"><a href="{guiones(m["name"])}/">Fiat {escape(m["name"])} {escape(v["version"])}</a></th>'
    f'<td>{pesos(subtotal(v))}</td></tr>'
    for m in modelos for v in m['variants'])
sin_flete = [m['name'] for m in modelos if not any(v['freight'] for v in m['variants'])]
nota = f" En {' y '.join('el ' + n for n in sin_flete)} la lista actual no cobra flete, formularios ni alistamiento, así que no figuran." if sin_flete else ''
tabla = (f'<p>Precios de referencia al {fecha}, con flete, formularios y patentamiento.{nota} Sellado y primera patente, aparte. '
         f'Consultas por WhatsApp: +54 9 11 6834-7348.</p><table class="sin-js">{filas}</table>')

html, n = re.subn(r'<noscript>(?!<style>).*?</noscript>', lambda _: f'<noscript>{tabla}</noscript>', html, flags=re.S)
exigir(n == 1, 'No encontré la tabla de <noscript>')
html = re.sub(r'(<span data-fecha>).*?(</span>)', rf'\g<1>{fecha}\g<2>', html)
html = re.sub(r'(<span data-lista>).*?(</span>)', rf'\g<1>{numero}\g<2>', html)

# Datos estructurados
hallado = re.search(r'^const ESCENA\s*=\s*\{(.*?)\};', html, re.M | re.S)
exigir(hallado, 'No encontré ESCENA en index.html')
escenas, pared = {}, {}
for renglon in filter(None, map(str.strip, hallado[1].splitlines())):
    valores = [a or b for a, b in re.findall(r"""'([^']*)'|"([^"]*)\"""", renglon)]
    blanco = re.search(r',\s*([01])\s*,', renglon)
    if len(valores) != 5 or not blanco or not re.fullmatch(r'#[0-9a-fA-F]{6}', valores[2]):
        raise SystemExit(f"No pude leer este renglón de ESCENA: {renglon}\nTiene que quedar así: 'Mobi':['mobi','#f9c341',0,'descripción de la escena','descripción de la portada'],")
    escenas[valores[0]], pared[valores[0]] = valores[1], [valores[2], blanco[1], valores[4]]

# Las fotos se revisan antes de escribir nada, para no dejar el sitio a medio hacer
faltan = []
for m in modelos:
    n = escenas.get(m['name'])
    if not n:
        print(f'Aviso: {m["name"]} no tiene escena propia. Agregá su línea en ESCENA y corré herramientas/imagenes.py')
        continue
    faltan += [ruta for ruta in ([f'escenas/{n}{s}.webp' for s in ('', '-1100', '-768', '-480')] + [f'portada/{n}{s}.webp' for s in ('', '-960', '-movil', '-750')]
                                 + [f'autos/{n}{s}.webp' for s in ('', '-200')] + [f'compartir/{n}.jpg']) if not (SITIO / 'assets' / ruta).exists()]
if faltan:
    raise SystemExit('Faltan fotos. Generalas con herramientas/imagenes.py o sacá el modelo de ESCENA:\n  assets/' + '\n  assets/'.join(faltan))
texto = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h)).strip()
preguntas = re.findall(r'<details(?: open)?><summary>(.+?)</summary><p>(.+?)</p></details>',
                      re.sub(r'(<span id="sin-flete">).*?(</span>)', lambda x: x[1] + nota + x[2], html))


def auto(m):
    totales = [subtotal(v) for v in m['variants']]
    slug = escenas.get(m['name'])
    ancla = f'{URL}{guiones(m["name"])}/'
    return {'@type': ['Product', 'Car'], 'name': 'Fiat ' + m['name'], 'url': ancla, 'brand': {'@type': 'Brand', 'name': 'Fiat'},
            'description': f'Fiat {m["name"]} 0 km. Versiones: ' + ', '.join(v['version'] for v in m['variants']) + '.',
            'image': f'{URL}assets/escenas/{slug}.webp' if slug else m['image'],
            'itemCondition': 'https://schema.org/NewCondition',
            'offers': {'@type': 'AggregateOffer', 'url': ancla, 'priceCurrency': 'ARS', 'lowPrice': min(totales),
                       'highPrice': max(totales), 'offerCount': len(totales), 'seller': {'@id': URL + '#vendedor'},
                       'offers': [{'@type': 'Offer', 'name': v['version'], 'price': subtotal(v), 'priceCurrency': 'ARS', 'url': ancla,
                                   'seller': {'@id': URL + '#vendedor'}} for v in m['variants']]}}


datos = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'WebSite', '@id': URL + '#sitio', 'name': 'Autos Transparentes', 'url': URL, 'inLanguage': 'es-AR'},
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
exigir(n == 1, 'No encontré los datos para Google')
html = re.sub(r'(<nav aria-label="Precios por modelo" id="paginas">).*?(</nav>)',
              lambda x: x[1] + ''.join(f'<a href="{guiones(m["name"])}/">Fiat {m["name"]}</a>' for m in modelos) + x[2], html)
# El primer auto de la portada sale con su precio aunque el JavaScript tarde
primero = next((m for m in modelos if m['name'] == 'Fastback'), modelos[0])
inicial = min(primero['variants'], key=subtotal)
html = re.sub(r'(id="p-nombre">).*?(</span>)', lambda x: x[1] + escape(f'Fiat {primero["name"]} {en_anio(inicial)}') + x[2], html)
html, n = re.subn(r'(id="p-wa" href=")[^"]*', lambda x: x[1] + WHATSAPP + quote(mensaje(primero, inicial)), html)
exigir(n == 1, 'No encontré el botón Consultar de la portada')
html = re.sub(r'(id="p-monto">).*?(</span>)', lambda x: x[1] + pesos(subtotal(inicial)) + x[2], html)


def tarjeta(k, m):
    """La tarjeta del catálogo, para que se vea aunque el JavaScript falle. Al cargar, index.html la reemplaza por la suya."""
    v, cantidad, nombre, pagina = min(m['variants'], key=subtotal), len(m['variants']), escape(m['name']), guiones(m['name'])
    n, grande = escenas.get(m['name']), k in (0, 1, 5, 6)
    foto = (f'<img src="assets/escenas/{n}-768.webp" srcset="assets/escenas/{n}-480.webp 480w,assets/escenas/{n}-768.webp 768w,assets/escenas/{n}-1100.webp 1100w,assets/escenas/{n}.webp 1536w" '
            f'sizes="(max-width:38.75em) {84 if k % 5 == 0 else 44}vw,(max-width:67.5em) 44vw,{44 if grande else 29}vw"' if n else f'<img src="{escape(m["image"])}"')
    return (f'<li class="modelo{" grande" if grande else ""}{" ancha" if k % 5 == 0 else ""}" style="--c:{pared.get(m["name"], ["#526070"])[0]}"><a class="foto" href="{pagina}/" tabindex="-1" aria-hidden="true">{foto} alt="" width="1536" height="1024" loading="lazy"></a>'
            f'<div class="pie"><div><h3><a href="{pagina}/"><span class="oculto">Fiat </span>{nombre}</a></h3><p class="version">{re.sub(r"( · modelo 20..)$", r"""<span class="anio">\1</span>""", escape(en_anio(v)))}</p></div>'
            f'<p class="precio"><span>{"Desde" if cantidad > 1 else "Precio"}</span><b>{pesos(subtotal(v))}</b><small>+ sellado <span class="cuanto">{pesos(round(v["listPrice"] * .03))} </span>y patente</small></p></div>'
            f'<div class="acciones"><a class="btn btn-noche" href="{pagina}/"><span>{f"<i>Ver </i>{cantidad} versiones" if cantidad > 1 else "<i>Ver </i>la cuenta"}</span><span class="oculto"> del Fiat {nombre}</span></a></div></li>')


html, n = re.subn(r'(<ul class="modelos" id="lista">).*?(</ul>)', lambda x: x[1] + ''.join(tarjeta(k, m) for k, m in enumerate(modelos)) + x[2], html, flags=re.S)
exigir(n == 1, 'No encontré la lista de modelos')
ARCHIVO.write_text(html, encoding='utf-8')

# Una página por modelo, para que Google y las redes muestren cada auto por separado
plantilla = Template((SITIO / 'herramientas' / 'modelo.html').read_text(encoding='utf-8'))


def medida(ruta):
    """Ancho y alto de un WebP, leídos de su encabezado."""
    d = ruta.read_bytes()[:30]
    if d[12:16] == b'VP8X':
        return int.from_bytes(d[24:27], 'little') + 1, int.from_bytes(d[27:30], 'little') + 1
    if d[12:16] == b'VP8L':
        n = int.from_bytes(d[21:25], 'little')
        return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
    return int.from_bytes(d[26:28], 'little') & 0x3FFF, int.from_bytes(d[28:30], 'little') & 0x3FFF


def otro(m):
    archivo = escenas.get(m['name'])
    mini = ''
    if archivo:
        ancho, alto = medida(SITIO / 'assets' / 'autos' / f'{archivo}.webp')
        mini = (f'<img src="../assets/autos/{archivo}-200.webp" srcset="../assets/autos/{archivo}-200.webp 200w,../assets/autos/{archivo}.webp {ancho}w" '
                f'sizes="107px" alt="" width="{ancho}" height="{alto}" loading="lazy">')
    return f'<li><a href="../{guiones(m["name"])}/">{mini}<b>{escape(m["name"])}</b><span>{"Desde " if len(m["variants"]) > 1 else ""}{pesos(min(map(subtotal, m["variants"])))}</span></a></li>'


def ficha(m, v, destacada, menor):
    renglones = [('Vehículo', v['price']), ('Flete, formularios y alistamiento', v['freight']), ('Patentamiento', v['registration'])]
    cuenta = ''.join(f'<div><dt>{q}</dt><dd>{pesos(n)}</dd></div>' for q, n in renglones if n)
    mas = subtotal(v) - subtotal(menor)
    dif = f'<span class="mas"><span class="largo">{pesos(mas)} más que la {escape(corta(m, menor))}</span><span class="corto">+{pesos(mas)}</span></span>' if mas else ''
    return (f'<li id="{guiones(v["version"])}"><h3>{escape(corta(m, v))}</h3><p class="explica">{escape(explica_corto(v))}</p><p class="total"><span>Subtotal</span> <strong>{pesos(subtotal(v))}</strong>{dif}</p><details{" open" if destacada else ""}><summary>La cuenta<span class="oculto"> del {escape(dicho(v))}</span></summary><dl>{cuenta}'
            f'<div class="aparte"><dt>Sellado, aparte al retirar</dt><dd>{pesos(round(v["listPrice"] * .03))}</dd></div></dl></details>'
            f'<a class="btn {"noche"}" href="{WHATSAPP}{quote(mensaje(m, v))}" target="_blank" rel="noopener noreferrer">Consultar'
            f'<span class="oculto"> por el Fiat {escape(m["name"])} {escape(dicho(v))} (abre WhatsApp en otra pestaña)</span></a></li>')


# Para el mapa del sitio: cada página lleva la fecha de su último cambio real
mapa = SITIO / 'sitemap.xml'
cambios = dict(re.findall(r'<loc>(.+?)</loc><lastmod>(.+?)</lastmod>', mapa.read_text(encoding='utf-8'))) if mapa.exists() else {}

for m in modelos:
    slug, nombre = guiones(m['name']), 'Fiat ' + m['name']
    archivo, (color, blanco, foto) = escenas.get(m['name']), pared.get(m['name'], ('#526070', '1', '0 km'))
    if archivo:
        ruta = f'../assets/portada/{archivo}'
        imagen = (f'<picture><source media="(max-width:51.25em),(max-width:67.5em) and (orientation:portrait)" srcset="{ruta}-750.webp 750w,{ruta}-movil.webp 960w" sizes="94vw">'
                  f'<img src="{ruta}.webp" alt="{nombre} {foto}" width="1536" height="864" fetchpriority="high"></picture>')
        escena = (f'<img src="../assets/escenas/{archivo}-768.webp" srcset="../assets/escenas/{archivo}-768.webp 768w,../assets/escenas/{archivo}-1100.webp 1100w,../assets/escenas/{archivo}.webp 1536w" '
                  f'sizes="(max-width:51.25em) 98vw,55vw" alt="" width="1536" height="1024" loading="lazy">')
    else:
        escena = ''
        imagen = f'<img class="sola" src="{escape(m["image"])}" alt="{escape(nombre)}">'
    versiones = sorted(m['variants'], key=subtotal)
    desde, cantidad = pesos(subtotal(versiones[0])), len(versiones)
    migas = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Fiat 0 km', 'item': URL},
        {'@type': 'ListItem', 'position': 2, 'name': nombre, 'item': f'{URL}{slug}/'}]}
    carpeta = SITIO / slug
    carpeta.mkdir(exist_ok=True)
    pagina = carpeta / 'index.html'
    antes = pagina.read_text(encoding='utf-8') if pagina.exists() else ''
    pagina.write_text(plantilla.substitute(
        nombre=escape(nombre), slug=slug, url=f'{URL}{slug}/', color=color, tinta='#fff' if blanco == '1' else '#0d1219', desde=desde,
        lista=numero, fecha=fecha, titulo_versiones='La cuenta completa' if cantidad == 1 else f'Las {cantidad} versiones',
        boton=f'<a class="btn {"claro" if blanco == "1" else "noche"}" href="#versiones">{"Ver la cuenta" if cantidad == 1 else f"Ver las {cantidad} versiones"}</a>',
        comparar='' if cantidad == 1 else f'<p class="comparar"><a href="../#comparar/{slug}">Comparar versiones lado a lado</a></p>',
        financiacion=WHATSAPP + quote(f'Hola Manuel, quiero ver opciones de financiación para el {nombre} 0 km.'),
        propuesta=WHATSAPP + quote(f'Hola Manuel, quiero hacer una propuesta por el {nombre} 0 km.'),
        consulta=f'{WHATSAPP}{quote(f"Hola Manuel, vi tu página y quiero consultar por el {nombre} 0 km, desde {desde} (Lista {numero}, {fecha}), sin sellado ni primera patente.")}',
        resumen=f'{escape(nombre)} 0 km en Buenos Aires desde {desde}. ' + ('Precio' if cantidad == 1 else f'Precio de sus {cantidad} versiones') + ' con vehículo, flete, formularios y patentamiento.'
        if versiones[0]['freight'] else f'{escape(nombre)} 0 km en Buenos Aires desde {desde}. Precio de cada versión con patentamiento. La lista actual no cobra flete ni formularios.',
        incluye='con flete, formularios y patentamiento' if versiones[0]['freight'] else 'con patentamiento. La lista actual no cobra flete ni formularios.',
        imagen=imagen, escena=escena, sellado=pesos(round(versiones[0]['listPrice'] * .03)), compartir=f'{URL}assets/compartir/{archivo}.jpg' if archivo else URL + 'assets/og.jpg',
        versiones=''.join(ficha(m, v, cantidad == 1, versiones[0]) for v in versiones),
        otros=''.join(otro(o) for o in modelos if o is not m),
        datos=json.dumps({'@context': 'https://schema.org', '@graph': [auto(m), datos['@graph'][1], migas]}, ensure_ascii=False).replace('</', '<\\/')),
        encoding='utf-8')
    if pagina.read_text(encoding='utf-8') != antes:
        cambios[f'{URL}{slug}/'] = str(date.today())

# La página de un modelo que salió de la lista se borra, para que no queden precios viejos publicados
for vieja in SITIO.glob('*/index.html'):
    if vieja.parent.name not in {guiones(m['name']) for m in modelos} and 'Generado por herramientas/actualizar.py' in vieja.read_text(encoding='utf-8'):
        vieja.unlink()
        if not any(vieja.parent.iterdir()):
            vieja.parent.rmdir()
        print(f'Borré la página /{vieja.parent.name}/: el modelo ya no está en la lista')

cambios[URL] = max(cambios.values())
paginas = [URL] + [f'{URL}{guiones(m["name"])}/' for m in modelos] + [URL + 'privacidad.html']
mapa.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                   + ''.join(f'  <url><loc>{p}</loc>{"" if p.endswith(".html") else f"<lastmod>{cambios.get(p, dia)}</lastmod>"}</url>\n' for p in paginas) + '</urlset>\n', encoding='utf-8')
print(f'Lista {numero} ({fecha}): {len(modelos)} modelos, {filas.count("<tr>")} versiones')
