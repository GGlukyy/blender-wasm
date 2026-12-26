// A/B: window redraw time + submits/passes/writes + touched wasm pages + process memory, per shading mode. env: Q, ENVJ (json), SH list (SOLID MATERIAL VOL NOVOL MANYS MANYM). scripts/ab_win.sh
import { execSync } from "node:child_process";
const { chromium } = await import("playwright-core");
const SH = (process.env.SH || "SOLID,MATERIAL").split(",");
const py = `
import bpy, sys, time
def out(*a): print(*a); sys.stdout.flush()
SH=${JSON.stringify(SH)}; st={'i':0,'p':0}; IT=${process.env.IT || 40}
def win(): return bpy.context.window_manager.windows[0]
def area(): return max((a for a in win().screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def prep(n):
    o=bpy.data.objects.get('Cube')
    if n=='VOL':
        m=bpy.data.materials.new('v'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); v=nt.nodes.new('ShaderNodeVolumePrincipled'); r=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(v.outputs[0],r.inputs['Volume']); o.data.materials.clear(); o.data.materials.append(m)
    if n=='NOVOL': o.data.materials.clear()
    if n.startswith('MANY') and 'many0' not in bpy.data.objects:
        for i in range(1000): # own mesh each, no instancing: one draw per object and pass
            c=bpy.data.objects.new('many%d'%i,o.data.copy()); c.location=((i%32-16)*.5,(i//32-16)*.5,0); c.scale=(.2,.2,.2); bpy.context.scene.collection.objects.link(c)
def tick():
    w=win(); a=area(); n=SH[st['i']] if st['i']<len(SH) else None
    if n is None: out('AB_DONE'); return None
    if st['p']==0:
        prep(n); a.spaces[0].shading.type={'VOL':'MATERIAL','NOVOL':'MATERIAL','SHADERS':'MATERIAL','SOLID2':'SOLID','MANYS':'SOLID','MANYM':'MATERIAL'}.get(n,n); st['p']=1; return ${process.env.SETTLE || 20}.0
    if st['p']==1:
        r=[]
        with bpy.context.temp_override(window=w,area=a,region=[r for r in a.regions if r.type=='WINDOW'][0]):
            for i in range(8):
                t=time.time(); bpy.ops.wm.redraw_timer(type='DRAW_WIN',iterations=IT); r.append((time.time()-t)/IT*1000)
        out('AB redraw',n,' '.join('%.2f'%x for x in sorted(r)[:4])); st['p']=2; return 4.0
    out('ABSNAP',n); st['p']=0; st['i']+=1; return 5.0
bpy.app.timers.register(tick,first_interval=6.0)
`;
const b = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const p = await (await b.newContext({ viewport: { width: 1400, height: 850 } })).newPage(); const cdp = await b.newBrowserCDPSession();
await p.addInitScript(([e, env]) => { window.__BARGS = ["--python-expr", e]; window.__CAPENV = env; const M = WebAssembly.Memory; WebAssembly.Memory = function (d) { const m = new M(d); window.__mem = m; return m; }; WebAssembly.Memory.prototype = M.prototype; }, [py, { WGPU_STATS: "1", ...JSON.parse(process.env.ENVJ || "{}") }]);
let done = 0, stats = "", shadow = ""; const q = [];
p.on("console", (m) => { const t = m.text(); if (t.includes("WGPU_STATS frame")) stats = t.slice(t.indexOf("dt=")); else if (t.includes("WGPU_SHADOW")) shadow = t.slice(t.indexOf("WGPU_SHADOW")); else if (t.includes("ABSNAP") && !t.includes("def ")) q.push(t.trim().split(" ").pop()); else if (/AB_DONE/.test(t) && !t.includes("def ")) done = 1; else if (/^(AB redraw|.*(Aborted|memory access|WGPU_UNCAPTURED|Validation))/.test(t)) console.log(t.slice(0, 300)); });
await p.goto("http://localhost:5173/?" + process.env.Q, { waitUntil: "load" });
await p.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await p.getByRole("button", { name: /Launch Blender/ }).click();
const seen = new Set();
for (let i = 0; i < 1500 && !(done && !q.length); i++) { await new Promise(r => setTimeout(r, 200)); if (!q.length) continue; const s = q.shift(); if (seen.has(s)) continue; seen.add(s);
  const r = await p.evaluate(() => { const u = new BigUint64Array(window.__mem.buffer); let n = 0; const P = 2048; for (let i = 0; i < u.length; i += P) { for (let k = 0; k < P; k++) if (u[i + k] !== 0n) { n++; break; } } return Math.round(n * 16 / 1024); });
  const pi = (await cdp.send("SystemInfo.getProcessInfo")).processInfo, mem = (ty) => { const ids = pi.filter(x => new RegExp(ty, "i").test(x.type)).map(x => x.id); if (!ids.length) return 0; return Math.max(...execSync(`powershell -NoProfile -Command "Get-Process -Id ${ids.join(",")} -ErrorAction SilentlyContinue | % { [int]($_.PrivateMemorySize64/1MB) }"`).toString().trim().split(/\s+/).map(Number)); };
  console.log(`AB mem ${s} wasm_touched=${r} renderer=${mem("renderer")} gpu=${mem("gpu")} | ${stats} | ${shadow}`); }
await b.close();
