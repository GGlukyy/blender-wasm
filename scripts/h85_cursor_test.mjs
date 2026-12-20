// H85: desktop keeps the mouse cursor visible during Bevel/G (warped at the edges); the web pointer lock hid it.
// Mouse (no touch): Tab, Ctrl+B drag → pointer lock + #soft-cursor visible near the moved position; Esc → hidden.
// Object Mode G drag → visible; idle mouse move → hidden. Output "H85 <case> ... ok|BAD" + "H85 PASS|FAIL".
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "";
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.goto("http://localhost:5173/" + (Q ? "?" + Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await wait(8000);
const box = await page.locator("#canvas").boundingBox();
const C = { x: box.x + box.width * 0.4, y: box.y + box.height * 0.45 };
await page.mouse.move(C.x, C.y); await page.keyboard.press("Escape"); await wait(1500);
const st = () => page.evaluate(() => { const s = document.getElementById("soft-cursor"); const r = s && s.getBoundingClientRect();
  return { lock: document.pointerLockElement ? document.pointerLockElement.id : "-", vis: s ? getComputedStyle(s).display : "missing", x: r ? Math.round(r.x) : 0, y: r ? Math.round(r.y) : 0,
    modal: window.Module._blender_web_modal_running ? window.Module._blender_web_modal_running() : -1 }; });
let bad = 0;
const check = (name, ok, info) => { if (!ok) bad++; console.log(`H85 ${name} ${JSON.stringify(info)} ${ok ? "ok" : "BAD"}`); };
async function moveRel(dx, dy, n = 20) { for (let i = 1; i <= n; i++) { await page.mouse.move(C.x + dx * i / n, C.y + dy * i / n); await wait(30); } }
await moveRel(30, 20); await wait(500);
let s = await st(); check("idle_hidden", s.vis === "none" && s.lock === "-", s);
await page.mouse.move(C.x, C.y); await wait(300);
await page.keyboard.press("Tab"); await wait(1500);
await page.mouse.move(C.x + 150, C.y + 80); await wait(300);
await page.keyboard.press("Control+b"); await wait(800);
await moveRel(100, 40); await wait(800);
s = await st();
await page.screenshot({ path: "out/h85_bevel.png" }).catch(() => {});
check("bevel_visible", s.lock === "canvas" && s.vis === "block" && s.modal === 1, s);
const tx = C.x + 150 + (C.x + 100 - (C.x + 150)), ty = C.y + 80 + (C.y + 40 - (C.y + 80));   /* lock start + movement */
check("bevel_pos", Math.abs(s.x - tx) < 25 && Math.abs(s.y - ty) < 25, { ...s, want: [Math.round(tx), Math.round(ty)] });
await page.keyboard.press("Escape"); await wait(1000);
await page.mouse.move(C.x + 5, C.y + 5); await wait(500);
s = await st(); check("after_esc_hidden", s.vis === "none" && s.lock === "-", s);
await page.keyboard.press("Tab"); await wait(1500);
await page.mouse.move(C.x, C.y); await wait(300);
await page.keyboard.press("g"); await wait(800);
await moveRel(60, -30); await wait(800);
s = await st(); check("objG_visible", s.lock === "canvas" && s.vis === "block", s);
await page.keyboard.press("Escape"); await wait(1000);
await page.mouse.move(C.x + 5, C.y + 5); await wait(500);
s = await st(); check("objG_esc_hidden", s.vis === "none", s);
console.log("H85 " + (bad ? "FAIL" : "PASS"));
await browser.close();
