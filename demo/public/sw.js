/* O1a: offline PWA service worker.
 * - Same-origin GETs are cached (Cache Storage) as they are fetched; once cached they are served from cache, so the app
 *   starts without network (iPad: "Add to Home Screen", airplane mode).
 * - Every response gets COOP/COEP/CORP headers (the page needs crossOriginIsolated for threads; cached/static hosts
 *   may not send them). Pattern: coi-serviceworker (MIT, gzuidhof).
 * - version.json (written by the build) is checked on each navigation; when it differs from the cached copy the page
 *   is told (message {type:"update-available"}) and the user decides ({type:"update"} moves the cache aside, then reload).
 * - O1c: before Blender starts the page sends {type:"check"}; on a difference it updates by itself (no banner, nothing to lose yet).
 * - The page posts {type:"precache", urls} with the resources it already loaded before the SW took control. */
const CACHE = "blender-web-offline";
/* G10 #16: an update used to delete the only offline copy before the new build was downloaded (connection lost then = the app does
 * not start at all). The old build stays in PREV until the new one has really started (page: {type:"ready"}); offline before that =
 * the whole old build comes back (never a mix of two builds). PREV_OK is written last: a half-made copy is never used. */
const PREV = CACHE + "-prev", PREV_OK = new URL("__prev_ok", self.location.href).href;
async function keepPrev() {
  try {
    if (await (await caches.open(PREV)).match(PREV_OK)) return; /* the current one never started: PREV is still the last good build */
    await caches.delete(PREV);
    const from = await caches.open(CACHE), to = await caches.open(PREV);
    for (const k of await from.keys()) { const r = await from.match(k); if (r) await to.put(k, r); }
    await to.put(PREV_OK, new Response("1"));
  } catch { await caches.delete(PREV); /* no space for two builds: as before */ }
}
async function restorePrevIfOffline() {
  if (!(await caches.has(PREV))) return;
  const prev = await caches.open(PREV);
  if (!(await prev.match(PREV_OK))) return;
  try { await fetch("version.json", { cache: "no-store", signal: AbortSignal.timeout(8000) }); return; } catch { /* offline */ }
  await caches.delete(CACHE);
  const to = await caches.open(CACHE);
  for (const k of await prev.keys()) if (k.url !== PREV_OK) { const r = await prev.match(k); if (r) await to.put(k, r); }
  await caches.delete(PREV);
}
const SKIP = /\/(ask\.txt|__telemetry|sw\.js)(\?|$)|^\/@|^\/node_modules\//;

const withIso = (res) => {
  if (!res || res.type === "opaque" || res.status === 0 || res.status === 206) return res;
  const h = new Headers(res.headers);
  h.set("Cross-Origin-Embedder-Policy", "require-corp");
  h.set("Cross-Origin-Opener-Policy", "same-origin");
  h.set("Cross-Origin-Resource-Policy", "cross-origin");
  return new Response(res.body, { status: res.status, statusText: res.statusText, headers: h });
};
/* G15 #3: the login page of a hotel / school wifi (redirect or 200 + HTML) must not be kept as one of our files */
const good = (url, res) => res.ok && res.status === 200 && !(/\.(js|json|wasm|zst|woff2|css|png|svg)$/.test(new URL(url, self.location.href).pathname) && (res.redirected || /text\/html/.test(res.headers.get("content-type") || "")));
const key = (req) => { const u = new URL(req.url); u.search = ""; u.hash = ""; return u.toString(); };

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

const notify = async (msg) => { for (const c of await self.clients.matchAll()) c.postMessage(msg); };

async function checkVersion() {
  try {
    const cache = await caches.open(CACHE);
    const net = await fetch("version.json", { cache: "no-store", signal: AbortSignal.timeout(8000) });
    if (!good("version.json", net)) return "unknown";
    const fresh = await net.clone().text();
    try { if (!JSON.parse(fresh).v) return "unknown"; } catch { return "unknown"; }
    const old = await cache.match("version.json");
    if (!old) { await cache.put("version.json", net); return "same"; }
    if ((await old.text()) !== fresh) { let v = null; try { v = JSON.parse(fresh).v; } catch { /* ne JSON */ } await notify({ type: "update-available", v }); return "update"; }
    return "same";
  } catch { return "unknown"; /* offline: nothing to check */ }
}

self.addEventListener("fetch", (e) => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin || SKIP.test(url.pathname) || req.headers.has("range")) return;
  e.respondWith((async () => {
    if (req.mode === "navigate") await restorePrevIfOffline().catch(() => {});
    const cache = await caches.open(CACHE);
    const hit = await cache.match(key(req));
    if (req.mode === "navigate") e.waitUntil(checkVersion());
    if (hit) return withIso(hit);
    try {
      /* H77: revalidate with the server (ETag → 304). A plain fetch may take the HTTP cache (GitHub Pages max-age=600) → right
       * after an update the SW cache was refilled with files of the OLD build (wgsl-cache.json, blender.js, index.html). */
      const net = await fetch(req.mode === "navigate" ? new Request(req.url, { cache: "no-cache", credentials: "same-origin" }) : new Request(req, { cache: "no-cache" }));
      if (req.mode === "navigate" && net.redirected) return Response.redirect(net.url, 302);
      if (good(req.url, net)) e.waitUntil(cache.put(key(req), net.clone()));
      return withIso(net);
    } catch (err) {
      if (req.mode === "navigate") { const idx = await cache.match(key(new Request(new URL("./", self.registration.scope)))); if (idx) return withIso(idx); }
      throw err;
    }
  })());
});

self.addEventListener("message", (e) => {
  const m = e.data || {};
  if (m.type === "precache") {
    e.waitUntil((async () => {
      const cache = await caches.open(CACHE);
      for (const u of m.urls || []) {
        try { const url = new URL(u, self.location.href); if (url.origin !== self.location.origin || SKIP.test(url.pathname)) continue;
          if (!(await cache.match(key(new Request(url))))) { const r = await fetch(url, { cache: "no-cache" }); if (good(url.href, r)) await cache.put(key(new Request(url)), r); } } catch { /* ignore */ }
      }
      await checkVersion();
    })());
  } else if (m.type === "check") {
    /* O1c: the page asks before it starts Blender; answer is update-available (from checkVersion) or {type:"version-ok"}. */
    e.waitUntil(checkVersion().then((r) => r !== "update" && notify({ type: "version-ok", state: r })));
  } else if (m.type === "ready") {
    e.waitUntil(caches.delete(PREV));
  } else if (m.type === "update") {
    /* G10 #7: only the tab that asked reloads now; the others save their work first (main.js "peer-updated"). */
    e.waitUntil(keepPrev().then(() => caches.delete(CACHE)).then(async () => {
      if (e.source) e.source.postMessage({ type: "updated", v: m.v });
      for (const c of await self.clients.matchAll()) if (!e.source || c.id !== e.source.id) c.postMessage({ type: e.source ? "peer-updated" : "updated", v: m.v });
    }));
  }
});
