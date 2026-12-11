// Cache the whole app so the home-screen icon opens instantly, even offline.
// Bump VERSION whenever any file below changes.
const VERSION = 'jotter-v2';
const FILES = ['./', './index.html', './app.css', './app.js', './lib/format.js', './lib/store.js',
  './assets/frame.png', './icon-180.png', './manifest.webmanifest'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// cache first, so launch never waits on the network
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((hit) => hit || fetch(e.request)));
});
