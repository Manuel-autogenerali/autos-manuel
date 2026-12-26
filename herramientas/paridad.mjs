// La página principal arma los precios con JavaScript y las páginas por modelo salen de actualizar.py.
// Esto comprueba que las dos digan lo mismo: nombre, explicación, subtotal, sellado y mensaje de WhatsApp.
import { readFileSync } from 'node:fs';

const html = readFileSync('index.html', 'utf8');
const modelos = JSON.parse(html.match(/^const MODELS\s*=\s*(\[.*\])/m)[1]);
const [, numero, fecha] = html.match(/^const LISTA\s*=\s*\{\s*numero\s*:\s*['"](.+?)['"]\s*,\s*fecha\s*:\s*['"](.+?)['"]/m);
const tomar = (nombre) => {
  const parte = html.match(new RegExp(`^const ${nombre} = [\\s\\S]*?;$`, 'm'));
  if (!parte) throw new Error(`No encontré ${nombre} en index.html`);
  return parte[0];
};
const { explica, corta, subtotal, sellado, money, waLink, guiones } = new Function(
  'LISTA',
  `${['nf', 'money', 'norm', 'guiones', 'subtotal', 'sellado', 'wa', 'enAnio', 'dicho', 'waLink'].map(tomar).join('\n')}
  ${html.match(/^const explica = [\s\S]*?^};/m)[0]}
  ${html.match(/^const corta = [\s\S]*?^};/m)[0]}
  return { explica, corta, subtotal, sellado, money, waLink, guiones };`,
)({ numero, fecha });
const escapa = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
let malas = 0,
  vistas = 0;
for (const m of modelos) {
  const pagina = readFileSync(`${guiones(m.name)}/index.html`, 'utf8');
  for (const v of m.variants) {
    vistas++;
    const ficha = pagina.split(`<li id="${guiones(v.version)}">`)[1]?.split('</li>')[0] ?? '';
    const mensaje = decodeURIComponent(ficha.match(/href="https:\/\/wa\.me\/\d+\?text=([^"]+)"/)?.[1] ?? '');
    const controles = {
      nombre: ficha.includes(`<h3>${escapa(corta(m, v))}</h3>`),
      explicación: ficha.includes(`<p class="explica">${escapa(explica(v).replace(/, (color naranja|precio si).*$/, ''))}</p>`),
      subtotal: ficha.includes(`<strong>${money(subtotal(v))}</strong>`),
      sellado: ficha.includes(`<dt>Sellado, aparte al retirar</dt><dd>${money(sellado(v))}</dd>`),
      'mensaje de WhatsApp': mensaje === decodeURIComponent(waLink(m, v).split('?text=')[1]),
    };
    const distintos = Object.keys(controles).filter((k) => !controles[k]);
    if (distintos.length) {
      malas++;
      console.log(`::error::${m.name} ${v.version}: no coincide ${distintos.join(', ')} entre index.html y la página del modelo`);
    }
  }
}
console.log(`${vistas} versiones comparadas, ${malas} distintas`);
process.exit(malas ? 1 : 0);
