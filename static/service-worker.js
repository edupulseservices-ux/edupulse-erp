const CACHE = "edupulse-pwa-v1";
const SHELL = ["/static/logo.png", "/static/favicon.png", "/static/manifest.webmanifest"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin === self.location.origin && url.pathname.startsWith("/static/")) {
    e.respondWith(caches.match(e.request).then(cached => cached || fetch(e.request)));
  }
});
