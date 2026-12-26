"""Genera todos los tamaños de las fotos de un modelo. Necesita Pillow (pip install pillow).
Uso, desde la carpeta del sitio:
  python3 herramientas/imagenes.py cronos --escena escena.png --portada portada.png --auto recorte.png
escena   el auto en la calle o en una casa, 1536x1024. Se usa en el catálogo y el comparador.
portada  el auto a la derecha sobre una pared lisa, 1536x864. Se usa en la portada y el detalle.
auto     el auto recortado con fondo transparente. Se usa en la fila de miniaturas.
Se puede pasar solo la que cambió."""
import argparse
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / 'assets'


def guardar(imagen, ruta, ancho=None, calidad=78):
    if ancho and ancho != imagen.width:
        imagen = imagen.resize((ancho, round(imagen.height * ancho / imagen.width)), Image.LANCZOS)
    destino = ASSETS / ruta
    destino.parent.mkdir(exist_ok=True)
    imagen.save(destino, quality=calidad, **({'method': 6} if destino.suffix == '.webp' else {'optimize': True}))


def escena(nombre, archivo):
    foto = Image.open(archivo).convert('RGB').resize((1536, 1024), Image.LANCZOS)
    for sufijo, ancho in ('', 1536), ('-1100', 1100), ('-768', 768), ('-480', 480):
        guardar(foto, f'escenas/{nombre}{sufijo}.webp', ancho, 66 if ancho == 1100 else 78)
    compartir(nombre, foto)


def compartir(nombre, foto):
    """La vista previa que muestran WhatsApp y las redes al compartir la página del modelo."""
    alto = round(foto.width * 630 / 1200)
    arriba = round((foto.height - alto) * .75)
    guardar(foto.crop((0, arriba, foto.width, arriba + alto)).resize((1200, 630), Image.LANCZOS), f'compartir/{nombre}.jpg')


def portada(nombre, archivo):
    foto = Image.open(archivo).convert('RGB').resize((1536, 864), Image.LANCZOS)
    guardar(foto, f'portada/{nombre}.webp', calidad=82)
    guardar(foto, f'portada/{nombre}-960.webp', 960)
    celular = foto.crop((440, 0, 1536, 864))
    guardar(celular, f'portada/{nombre}-movil.webp', 960, 70)
    guardar(celular, f'portada/{nombre}-750.webp', 750, 70)


def auto(nombre, archivo):
    recorte = Image.open(archivo).convert('RGBA')
    guardar(recorte, f'autos/{nombre}.webp', 360, 82)
    guardar(recorte, f'autos/{nombre}-200.webp', 200, 82)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('nombre', help='el mismo que figura en ESCENA, en index.html')
    for paso in escena, portada, auto:
        p.add_argument('--' + paso.__name__)
    a = p.parse_args()
    for paso in escena, portada, auto:
        if getattr(a, paso.__name__):
            paso(a.nombre, getattr(a, paso.__name__))
    print('Listo. Ahora corré python3 herramientas/actualizar.py')
