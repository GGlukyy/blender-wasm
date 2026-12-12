// T1 + Q1: test browsers must not bother Lukáš. Loaded by node.cmd in p2win (see pw_win_setup.sh) via --import, so it applies to
// every test without edits. Only launches asking for a visible window (headless:false) are changed.
// Q1 (11. 12., "loops steal my mouse while I type/play"): default = HEADLESS Chrome (new headless, same real GPU: adapter nvidia
// like headed, scripts/q1_adapter_probe.mjs) → no window, no focus steal, no pointer lock on the real cursor.
// Mode: env PW_QUIET or first line of p2win/pw_quiet.txt: "headless" (default) | "offscreen" (old T1: headed window off screen,
// pointer lock disabled) | "off" (visible window, debugging). SHOW=1 = "off". Offscreen position: PW_WIN_POS / p2win/pw_win_pos.txt.
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";

const firstLine = (f) => { try { return readFileSync(new URL(f, import.meta.url), "utf8").split(/\r?\n/)[0].trim(); } catch (_) { return ""; } };
let mode = process.env.SHOW === "1" ? "off" : process.env.PW_QUIET || firstLine("./pw_quiet.txt") || "headless";
let pos = process.env.PW_WIN_POS || firstLine("./pw_win_pos.txt") || "-3000,0";
if (pos === "off" && mode === "offscreen") mode = "off";
if (mode !== "off") {
  /* A hidden/occluded window would otherwise stop drawing and throttle timers. */
  const KEEP = ["--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--disable-features=CalculateNativeWinOcclusion"];
  const ADD = mode === "headless" ? KEEP : [`--window-position=${pos}`, ...KEEP];
  /* Offscreen windows still get focus: a granted Pointer Lock would capture the REAL cursor. Blender then stays on absolute
   * coordinates (no pointerlockchange), like a refused lock. Headless has no OS window, so the lock stays real there. */
  const NOLOCK = "Element.prototype.requestPointerLock = function () { return Promise.resolve(); };";
  const launch = chromium.launch.bind(chromium), persistent = chromium.launchPersistentContext.bind(chromium);
  const opts = (o = {}) => o.headless === false ? { ...o, headless: mode === "headless", args: [...(o.args || []), ...ADD] } : o;
  const lockOff = async (c) => { if (mode === "offscreen") await c.addInitScript(NOLOCK); return c; };
  chromium.launch = async (o) => {
    const b = await launch(opts(o));
    if (o && o.headless === false && mode === "offscreen") {
      const nc = b.newContext.bind(b), np = b.newPage.bind(b);
      b.newContext = async (...x) => lockOff(await nc(...x));
      b.newPage = async (...x) => { const p = await np(...x); await p.addInitScript(NOLOCK); return p; };
    }
    return b;
  };
  chromium.launchPersistentContext = async (dir, o) => {
    const c = await persistent(dir, opts(o));
    return o && o.headless === false ? lockOff(c) : c;
  };
}
/* L2 (12. 12.): the web shell picks Czech/English from navigator.language. Existing tests assert Czech banner texts, so
 * every test browser runs as cs-CZ unless PW_LANG says otherwise (English: PW_LANG=en-US or the page's ?lang=en). */
{
  const lang = process.env.PW_LANG || "cs-CZ";
  const addLang = (o = {}) => ({ ...o, args: [...(o.args || []).filter((a) => !a.startsWith("--lang=")), `--lang=${lang}`] });
  const l0 = chromium.launch.bind(chromium), p0 = chromium.launchPersistentContext.bind(chromium);
  chromium.launch = (o) => l0(addLang(o));
  chromium.launchPersistentContext = (dir, o) => p0(dir, addLang(o));
}
