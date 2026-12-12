/* M3 (Lukáš 9. 12., iPad Jetsam: two Blender instances 1.8 + 1.8 GB → WebKit GPU process killed).
 * Every running Blender holds a Web Lock "blender-run|<id>|<build>|<start ms>" (visible to other tabs via
 * navigator.locks.query(), also while that tab is suspended in the background). Before launching, the page
 * looks for such locks: iPad = full-screen warning that blocks the start, PC = bar only.
 * "Zavřít druhý Blender" asks the other page (BroadcastChannel) to save its work into the autosave (O1d path)
 * and leave for closed.html → its memory is freed; the new start then restores that autosave (R1).
 * Limits: home-screen app and Safari tab have separate storage on iOS → they don't see each other. */
const ID = Math.random().toString(36).slice(2, 8);
import { csen } from "./i18n.js";
const PFX = "blender-run|";
const ch = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("blender-instance") : null;
const q = new URLSearchParams(location.search);
let running = false;

async function others() {
  if (!navigator.locks || !navigator.locks.query) return [];
  try {
    const held = ((await navigator.locks.query()).held || []).map((l) => l.name).filter((n) => n && n.startsWith(PFX));
    return held.map((n) => { const [, id, v, t] = n.split("|"); return { id, v: +v || 0, t: +t || 0 }; }).filter((o) => o.id !== ID);
  } catch { return []; }
}

const css = "position:fixed;z-index:100001;font:16px system-ui,sans-serif;color:#fff;";
const btn = (label, primary) => { const b = document.createElement("button"); b.textContent = label;
  b.style.cssText = "margin:6px;font:600 16px system-ui;padding:10px 16px;border-radius:8px;border:0;" + (primary ? "background:#e87d0d;color:#111" : "background:#444;color:#fff"); return b; };
const ago = (t) => { const m = Math.round((Date.now() - t) / 60000); return t ? (m < 1 ? csen("právě teď", "just now") : csen("před " + m + " min", m + " min ago")) : "?"; };

/* Ask the others to save + close; resolves true when their locks are gone (max 25 s). */
async function closeOthers(list, status) {
  for (const o of list) ch && ch.postMessage({ type: "quit", to: o.id, from: ID });
  for (let i = 0; i < 50; i++) {
    await new Promise((r) => setTimeout(r, 500));
    const left = (await others()).filter((o) => list.some((x) => x.id === o.id));
    if (!left.length) return true;
    if (status) status.textContent = csen("Ukládám a zavírám druhý Blender… ", "Saving and closing the other Blender… ") + Math.round(i / 2) + " s";
  }
  return false;
}

/* Called by start() before Blender boots. Returns when the user may continue. */
export async function instanceGate({ blocking, tel }) {
  if (q.get("instguard") === "0" || (navigator.webdriver && q.get("instguard") !== "1")) return;
  const list = await others();
  if (!list.length) return;
  console.log("M3 other Blender instances:", JSON.stringify(list));
  tel && tel("multi_instance", { n: list.length, others: list, blocking });
  if (!blocking) { /* PC: bar only (plenty of RAM), start goes on; closing the other after our own start could overwrite its autosave */
    const b = document.createElement("div"); b.id = "inst-warn";
    b.style.cssText = css + "left:0;right:0;top:0;background:#8a5a00;padding:8px 14px;text-align:center";
    b.textContent = csen("⚠️ Blender je otevřený i v jiné kartě (spuštěný ", "⚠️ Blender is also open in another tab (started ") + ago(list[0].t) + csen(") — dva Blendery = dvojnásobek paměti. ", ") — two Blenders = twice the memory. ");
    const x = btn("OK"); x.style.margin = "0 0 0 8px"; x.style.padding = "4px 10px"; x.onclick = () => b.remove(); b.appendChild(x);
    document.body.appendChild(b); setTimeout(() => b.remove(), 15000);
    return;
  }
  await new Promise((done) => {
    const box = document.createElement("div"); box.id = "inst-warn";
    box.style.cssText = css + "inset:0;background:rgba(10,10,10,.96);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:24px";
    const msg = document.createElement("div"); msg.style.cssText = "max-width:640px;line-height:1.4";
    msg.innerHTML = csen("<b>⚠️ Blender je otevřený i jinde</b> (jiná karta, spuštěný ", "<b>⚠️ Blender is already open elsewhere</b> (another tab, started ") + ago(list[0].t) + ").<br>" +
      csen("Dva Blendery = dvojnásobek paměti a iPad pak spadne. Zavři ten druhý.", "Two copies use twice the memory and the iPad will crash. Close the other one.");
    const status = document.createElement("div"); status.style.cssText = "margin-top:8px;min-height:1.4em;opacity:.85";
    const row = document.createElement("div");
    const bClose = btn(csen("Zavřít druhý Blender (uloží práci)", "Close the other Blender (saves its work)"), true), bGo = btn(csen("Pokračovat stejně", "Continue anyway"));
    row.append(bClose, bGo); box.append(msg, row, status); document.body.appendChild(box);
    const finish = (why) => { console.log("M3 gate " + why); tel && tel("multi_instance_choice", { why }); box.remove(); done(); };
    bGo.onclick = () => finish("continue");
    bClose.onclick = async () => {
      bClose.disabled = bGo.disabled = true;
      const ok = await closeOthers(list, status);
      if (ok) { status.textContent = csen("Druhý Blender zavřen, spouštím…", "Other Blender closed, starting…"); setTimeout(() => finish("closed"), 400); return; }
      bClose.disabled = bGo.disabled = false;
      status.textContent = csen("Druhý Blender neodpovídá (asi je uspaný na pozadí). Přepni se do něj a zavři ho, pak klepni Pokračovat.", "The other Blender does not answer (probably suspended in the background). Switch to it and close it, then tap Continue.");
      tel && tel("multi_instance_choice", { why: "timeout" });
    };
  });
}

/* Called once Blender starts: hold the lock for the page's lifetime, announce, and react to quit requests. */
export function instanceRunning({ version, save, tel }) {
  if (running) return; running = true;
  const t0 = Date.now();
  if (navigator.locks) navigator.locks.request(PFX + ID + "|" + (version || 0) + "|" + t0, () => new Promise(() => {})).catch(() => {});
  if (!ch) return;
  ch.postMessage({ type: "started", from: ID });
  ch.onmessage = async (e) => {
    const d = e.data || {};
    if (d.type === "started" && d.from !== ID && !document.getElementById("inst-bar")) {
      const b = document.createElement("div"); b.id = "inst-bar";
      b.style.cssText = css + "left:50%;top:8px;transform:translateX(-50%);background:#8a5a00;padding:8px 14px;border-radius:8px;max-width:92vw;text-align:center";
      b.innerHTML = csen("⚠️ Blender byl spuštěn i v jiné kartě — dva = dvojnásobek paměti. ", "⚠️ Blender was started in another tab too — two = twice the memory. ");
      const x = btn("OK"); x.style.margin = "0 0 0 8px"; x.style.padding = "4px 10px"; x.onclick = () => b.remove(); b.appendChild(x);
      document.body.appendChild(b);
      tel && tel("multi_instance_peer", { from: d.from });
    }
    if (d.type === "quit" && d.to === ID) {
      console.log("M3 quit requested by " + d.from);
      tel && tel("multi_instance_quit", { from: d.from });
      const st = await save();
      console.log("M3 quit state " + st);
      if (st === "saved" || st === "clean") location.replace("closed.html");
    }
  };
}
