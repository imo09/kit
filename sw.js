/* scorta - funzionamento senza rete: prima la copia salvata, poi la rete */
const V = 'scorta-0.2-3b030480ea';
const FILE = ['./', 'index.html', 'manifest.webmanifest', 'icona-192.png', 'icona-512.png', 'icona-maskable.png', 'apple-touch-icon.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(FILE))));
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(k => Promise.all(k.filter(x => x !== V).map(x => caches.delete(x)))).then(() => self.clients.claim())
));
self.addEventListener('message', e => { if (e.data === 'aggiorna') self.skipWaiting(); });
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  e.respondWith(
    caches.match(r, { ignoreSearch: true }).then(c => c || fetch(r).then(res => {
      if (res.ok && res.type === 'basic') { const copia = res.clone(); caches.open(V).then(x => x.put(r, copia)); }
      return res;
    }).catch(() => caches.match('index.html')))
  );
});
