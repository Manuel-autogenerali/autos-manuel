// Las siglas de cada versión se traducen en index.html (explica) y en actualizar.py: esto comprueba que digan lo mismo.
import { readFileSync } from 'node:fs';

const html = readFileSync('index.html', 'utf8');
const modelos = JSON.parse(html.match(/^const MODELS\s*=\s*(\[.*\])/m)[1]);
const explica = new Function(html.match(/^const explica = [\s\S]*?^};/m)[0] + 'return explica;')();
const escapa = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
let malas = 0,
  vistas = 0;
for (const m of modelos) {
  const carpeta = m.name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-');
  const pagina = readFileSync(`${carpeta}/index.html`, 'utf8');
  for (const v of m.variants) {
    vistas++;
    const texto = explica(v).replace(/, (color naranja|precio si).*$/, '');
    if (!pagina.includes(`<h3>${escapa(v.version.replace(/ · MY\d\d$/, ''))}</h3><p class="explica">${escapa(texto)}</p>`)) {
      malas++;
      console.log(`::error::${m.name} ${v.version}: index.html dice «${texto}» y la página del modelo no`);
    }
  }
}
console.log(`${vistas} versiones comparadas, ${malas} distintas`);
process.exit(malas ? 1 : 0);
