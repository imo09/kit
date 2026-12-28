// Dopo ogni modifica al codice dentro index.html: ricalcola l'impronta dello script nella regola di sicurezza e la versione del service worker.
// Uso, dalla cartella della repo: node _strumenti/impronta.mjs
import fs from 'node:fs';
import { createHash } from 'node:crypto';
let h = fs.readFileSync('index.html', 'utf8');
const codice = h.slice(h.indexOf('<script>') + 8, h.lastIndexOf('</script>'));
h = h.replace(/script-src 'sha256-[^']+'/, `script-src 'sha256-${createHash('sha256').update(codice).digest('base64')}'`);
fs.writeFileSync('index.html', h);
const v = codice.match(/const VERSIONE = '([^']+)'/)[1], i = createHash('sha256').update(h).digest('hex').slice(0, 10);
fs.writeFileSync('sw.js', fs.readFileSync('sw.js', 'utf8').replace(/const V = '[^']+'/, `const V = 'scorta-${v}-${i}'`));
console.log('scorta', v, i);
