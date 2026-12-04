// Kill switch. CEO-Pay registers NO service worker. If a browser still has one installed for this
// origin (e.g. from another app that once ran on the same localhost port), the browser fetches this
// file on its next update check, installs it, and this worker removes every cache, unregisters itself
// and reloads the open tabs so they get the real app from the server.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) await caches.delete(key);
    await self.registration.unregister();
    for (const client of await self.clients.matchAll({ type: "window" })) client.navigate(client.url);
  })());
});
