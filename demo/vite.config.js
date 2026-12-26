import { defineConfig } from "vite";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

/* M0 telemetry: the page (demo/src/telemetry.js) POSTs JSON samples to /__telemetry;
 * each line is appended to out/ipad/tel_<date>.jsonl so iPad runs can be read on the PC. */
const telemetryPlugin = () => ({
  name: "blender-telemetry",
  configureServer(server) {
    const dir = path.resolve(__dirname, "../out/ipad");
    server.middlewares.use("/__telemetry", (req, res) => {
      if (req.method !== "POST") { res.statusCode = 405; res.end(); return; }
      const chunks = [];
      req.on("data", (c) => chunks.push(c));
      req.on("end", () => {
        try {
          fs.mkdirSync(dir, { recursive: true });
          const file = path.join(dir, "tel_" + new Date().toISOString().slice(0, 10) + ".jsonl");
          const body = Buffer.concat(chunks).toString("utf8").trim();
          const ua = String(req.headers["user-agent"] || "").slice(0, 120);
          for (const line of body.split("\n")) {
            if (!line) continue;
            let o; try { o = JSON.parse(line); } catch { o = { raw: line.slice(0, 500) }; }
            o.srv_t = Date.now(); o.ua = ua;
            fs.appendFileSync(file, JSON.stringify(o) + "\n");
          }
        } catch (e) { console.error("telemetry:", e); }
        res.statusCode = 204; res.end();
      });
    });
  },
});

/* D3a (jen dev server): blender.js se servíruje s upravenou abort(): do hlášení onAbort přidá JS+wasm stack VLÁKNA, které
 * abortlo (jinak má telemetrie jen stack hlavního vlákna). Soubor na disku zůstává beze změny. */
const abortStackPlugin = () => ({
  name: "blender-abort-stack",
  configureServer(server) {
    server.middlewares.use((req, res, next) => {
      const m = /^\/(blender(?:-pc)?)\.js(\?|$)/.exec(req.url || ""); if (!m) return next();
      try {
        /* publicDir z konfigurace (vite.53.config.js servíruje out/pub53, ne public/) — jinak by 5.3 wasm dostal 5.2 glue
         * ("invoke_viiiiijii: function import requires a callable"). */
        const src = fs.readFileSync(path.join(server.config.publicDir, m[1] + ".js"), "utf8")
          .replace('gst.wgpu_live = Object.keys(WebGPU.Internals.jsObjects).length;', '{ const _jo = WebGPU.Internals.jsObjects; gst.wgpu_live = Object.keys(_jo).length; const _h = {}; for (const k in _jo) { const o = _jo[k]; let n = o && o.constructor ? o.constructor.name : typeof o; if (n === "GPUBuffer") n += ":" + (o.label || "") + "/" + o.size + "/" + o.usage; _h[n] = (_h[n] || 0) + 1; } gst.live_types = _h; }')
          /* used keys of the shader seed -> out/wgsl_hits.txt (scripts/wgsl_prune.py) */
          .replace("globalThis.__WGSL_CACHE_HIT__ = v;", 'globalThis.__WGSL_CACHE_HIT__ = v; { const _s = globalThis.__wgslSeen || (globalThis.__wgslSeen = new Set()), _k = UTF8ToString(key); if (!_s.has(_k)) { _s.add(_k); if (seed_url) fetch(new URL("/__wgslhit", UTF8ToString(seed_url)), { method: "POST", body: _k }).catch(() => {}); } }')
          .replace('Module["onAbort"]?.(what);', 'try { Module["onAbort"]?.(String(what) + " @@STACK@@ " + (ENVIRONMENT_IS_PTHREAD ? "[pthread " + (typeof _pthread_self === "function" ? _pthread_self() : "?") + "] " : "[main] ") + new Error().stack); } catch (e) { Module["onAbort"]?.(what); }');
        res.setHeader("Content-Type", "text/javascript");
        for (const [k, v] of Object.entries(isolationHeaders)) res.setHeader(k, v);
        res.end(src);
      } catch (e) { next(); }
    });
  },
});

/* Blender-wasm needs SharedArrayBuffer (pthreads): cross-origin isolation on
 * both the dev server and the preview server. */
const isolationHeaders = {
  "Cross-Origin-Opener-Policy": "same-origin",
  "Cross-Origin-Embedder-Policy": "require-corp",
  "Cross-Origin-Resource-Policy": "cross-origin",
};

/* R0: RELEASE=1 (scripts/package_itch.sh) builds the itch.io page: telemetry code disabled (__RELEASE__); credit + source links are in Blender (status bar, Help menu; main.js creditPy). */
const PAGES = !!process.env.PAGES, RELEASE = !!process.env.RELEASE || PAGES; /* O1b: GitHub Pages build (RELEASE + service worker) */

/* O1a: version.json (build time) for the service worker's update check. L7: + the exact source of this page and of both wasm files
 * (public/source.json, written when a build is linked: scripts/source_stamp.py). */
const buildSource = () => {
  const git = (...a) => { try { return execFileSync("git", ["-C", __dirname, ...a], { encoding: "utf8" }).trim(); } catch { return ""; } };
  let src = {}; try { src = JSON.parse(fs.readFileSync(path.resolve(__dirname, "public/source.json"), "utf8")); } catch { /* no stamp: package_licenses.py stops the packaging */ }
  const pick = (s) => s && { fork: s.fork, port: s.port };
  return { page: git("rev-parse", "HEAD") + (git("status", "--porcelain", "--", ".") ? "-dirty" : ""), lean: pick(src.blender), pc: pick(src["blender-pc"]) };
};
const versionPlugin = () => ({
  name: "blender-version-json",
  generateBundle() { this.emitFile({ type: "asset", fileName: "version.json", source: JSON.stringify({ v: Date.now(), ...buildSource() }) }); },
});

const wgslHitPlugin = () => {
  const file = path.resolve(__dirname, "../out/wgsl_hits.txt"), seen = new Set();
  return { name: "blender-wgsl-hits", configureServer(server) {
    server.middlewares.use("/__wgslhit", (req, res) => {
      let k = ""; req.on("data", (c) => { k += c; });
      req.on("end", () => { if (!fs.existsSync(file)) seen.clear(); /* deleted = start again */ if (/^v1:[vfc]:[0-9a-f]{16}:\d+$/.test(k) && !seen.has(k)) { seen.add(k); fs.appendFileSync(file, k + "\n"); } res.statusCode = 204; res.end(); });
    });
  } };
};

export default defineConfig({
  define: { __RELEASE__: JSON.stringify(RELEASE), __PAGES__: JSON.stringify(PAGES) },
  plugins: [telemetryPlugin(), wgslHitPlugin(), abortStackPlugin(), versionPlugin()],
  /* Emit relative asset URLs (./assets/...) so the built site works when served
   * from any subpath, not just the domain root. The runtime fetches
   * (blender.wasm.zst, assets.tar.zst, manifest.json, blender.js) are already
   * document-relative in main.js, so they follow the page's location too. */
  base: "./",
  server: {
    headers: isolationHeaders,
    allowedHosts: true
  },
  preview: { headers: isolationHeaders },
  build: { target: "esnext" },
});
