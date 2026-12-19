// G1: Blender saves into a "picked local folder" (localdir wasmfs backend). The native picker can't be automated, so an
// OPFS directory handle stands in (same FileSystemDirectoryHandle API). After the saves we read the folder itself.
import { readFileSync, writeFileSync } from "node:fs";
import { chromium } from "playwright-core";
const py = Buffer.from(readFileSync("g1_localdir_test.py", "utf8")).toString("base64");
const expr = `import base64\nexec(compile(base64.b64decode('${py}').decode(), 'g1', 'exec'), {'__name__': '__main__'})`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const lines = []; let done = false, ready = false, saved = false;
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("OPS"); if (i < 0) return; const s = t.slice(i); lines.push(s);
  if (s.startsWith("OPS g1 ready")) ready = true; if (s.startsWith("OPS g1 saved")) saved = true; if (s.includes("OPS_DONE")) done = true; });
page.on("pageerror", (e) => lines.push("PAGEERR " + (e.stack || e.message)));
await page.addInitScript((a) => { window.__BARGS = ["--python-expr", a]; }, expr);
await page.goto("http://localhost:5173/", { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
const wait = async (f, s) => { for (let i = 0; i < s * 2 && !f(); i++) await new Promise(r => setTimeout(r, 500)); return f(); };
if (!(await wait(() => ready, 280))) lines.push("OPS g1 ERR never ready");
else {
  const r = await page.evaluate(async () => {
    const root = await navigator.storage.getDirectory();
    try { await root.removeEntry("g1proj", { recursive: true }); } catch (e) {}
    const dir = await root.getDirectoryHandle("g1proj", { create: true });
    const w = await (await dir.getFileHandle("keep.txt", { create: true })).createWritable(); await w.write("x"); await w.close();
    await new Promise((res, rej) => { const rq = indexedDB.open("blender-localmount", 1);
      rq.onupgradeneeded = () => { if (!rq.result.objectStoreNames.contains("handles")) rq.result.createObjectStore("handles", { keyPath: "key" }); };
      rq.onsuccess = () => { const tx = rq.result.transaction("handles", "readwrite"); tx.objectStore("handles").put({ key: "/mnt/proj", handle: dir });
        tx.objectStore("handles").put({ key: "current", handle: dir }); tx.oncomplete = res; tx.onerror = () => rej(tx.error); }; rq.onerror = () => rej(rq.error); });
    const rc = window.Module.ccall("wasmfs_mount_localdir", "number", ["string", "string"], ["/mnt/proj", "F\tkeep.txt"]);
    let st = 0; for (let i = 0; i < 300 && st === 0; i++) { await new Promise(r => setTimeout(r, 50)); st = window.Module.ccall("wasmfs_localdir_mount_status", "number", [], []); }
    return "rc=" + rc + " status=" + st;
  });
  lines.push("OPS g1 mount " + r);
  if (await wait(() => saved, 120)) {
    await new Promise(r => setTimeout(r, 1500)); // > 250 ms debounced stream close
    const disk = await page.evaluate(async () => {
      const dir = await (await navigator.storage.getDirectory()).getDirectoryHandle("g1proj");
      const ents = []; let blend = null;
      for await (const [n, h] of dir.entries()) { if (h.kind !== "file") continue; const f = await h.getFile(); ents.push(n + ":" + f.size);
        if (n === "scene.blend") { const b = new Uint8Array(await f.arrayBuffer()); let s = ""; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); blend = btoa(s); } }
      return { ents: ents.sort(), blend };
    });
    lines.push("OPS g1 disk " + JSON.stringify(disk.ents));
    if (disk.blend) writeFileSync("out/g1_disk_scene.blend", Buffer.from(disk.blend, "base64"));
  } else lines.push("OPS g1 ERR never saved");
  await wait(() => done, 60);
}
lines.forEach(l => console.log(l.slice(0, 400)));
if (!done) console.log("OPS_TIMEOUT");
await browser.close();
