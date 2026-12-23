// Where is a frozen Blender waiting? stacks(browser): stops every worker with the debugger (works inside Atomics.wait too) and prints the wasm
// frames as `$func<index>`. Names: scripts/wasm_func_names.py <full.wasm of the same link> <index…> (out/wasm_full, or a WASM_KEEP_NAMES=1 build).
export async function stacks(browser, max = 40) {
  const cdp = await browser.newBrowserCDPSession(); let id = 1; const pend = new Map(), paused = new Map();
  cdp.on("Target.receivedMessageFromTarget", (e) => { const m = JSON.parse(e.message); if (m.method === "Debugger.paused") paused.set(e.sessionId, m.params.callFrames); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
  const call = (sessionId, method, params = {}) => new Promise((res) => { const i = id++; pend.set(i, res); cdp.send("Target.sendMessageToTarget", { sessionId, message: JSON.stringify({ id: i, method, params }) }).catch((e) => res({ error: String(e) }));
    setTimeout(() => { if (pend.has(i)) { pend.delete(i); res({ error: "timeout" }); } }, 8000); });
  let n = 0; const sess = [];
  for (const t of (await cdp.send("Target.getTargets")).targetInfos.filter((t) => t.type === "worker")) {
    const { sessionId } = await cdp.send("Target.attachToTarget", { targetId: t.targetId, flatten: false }); sess.push(sessionId); call(sessionId, "Debugger.enable"); call(sessionId, "Debugger.pause"); }
  await new Promise((r) => setTimeout(r, 9000));
  for (const s of sess) { const f = paused.get(s); console.log(`STACK worker ${n++} ` + (f ? "" : "(not stopped)")); if (f) console.log(f.slice(0, max).map((c) => "   " + (c.functionName || "?") + " @" + c.location.columnNumber).join("\n")); }
}
