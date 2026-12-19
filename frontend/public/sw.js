const cacheName = 'jarvis-shell-1'
self.addEventListener('install', (e) =>
  e.waitUntil(
    caches
      .open(cacheName)
      .then((c) => c.addAll(['/', '/mark.svg', '/manifest.webmanifest']))
      .then(() => self.skipWaiting()),
  ),
)
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()))
self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/'))
    return
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        if (res.ok) {
          const copy = res.clone()
          caches.open(cacheName).then((c) => c.put(e.request, copy))
        }
        return res
      })
      .catch(async () => (await caches.match(e.request)) || Response.error()),
  )
})
