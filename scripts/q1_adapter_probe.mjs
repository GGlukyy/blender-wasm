// Q1 probe: WebGPU adapter in headed vs headless Chrome.
const { chromium } = await import("playwright-core");
for (const headless of process.env.HEADED ? [false, true] : [true]) {
  const b = await chromium.launch({ headless, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", ...(process.env.EXTRA ? process.env.EXTRA.split(" ") : [])] });
  const p = await b.newPage(); await p.goto("http://localhost:5173/closed.html").catch(() => p.goto("about:blank"));
  const r = await p.evaluate(async () => { if (!navigator.gpu) return "no navigator.gpu"; const a = await navigator.gpu.requestAdapter(); if (!a) return "no adapter";
    const i = a.info || {}; return JSON.stringify({ vendor: i.vendor, arch: i.architecture, desc: i.description, fallback: a.isFallbackAdapter, ua: navigator.userAgent.slice(0, 120) }); });
  console.log("Q1 headless=" + headless, r); await b.close();
}
