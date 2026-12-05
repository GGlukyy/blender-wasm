// Mean/max abs RGB diff of two PNGs inside a box, via Chrome canvas (no PNG lib). Args: a.png b.png x0 y0 x1 y1
// n40 = pixels with any channel differing > 40 (catches small features like 1 px vs 5 px dots that barely move the mean).
const { chromium } = await import(process.env.PW || "playwright");
const { readFileSync } = await import("node:fs");
const [a, b, x0, y0, x1, y1] = process.argv.slice(2);
const u = (p) => "data:image/png;base64," + readFileSync(p).toString("base64");
const br = await chromium.launch({ executablePath: process.env.CHROME }); const pg = await br.newPage();
const r = await pg.evaluate(async ([ua, ub, bx]) => {
  const ld = (s) => new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.src = s; });
  const [ia, ib] = await Promise.all([ld(ua), ld(ub)]); const w = bx[2] - bx[0], h = bx[3] - bx[1];
  const px = (im) => { const c = new OffscreenCanvas(w, h), x = c.getContext("2d"); x.drawImage(im, -bx[0], -bx[1]); return x.getImageData(0, 0, w, h).data; };
  const da = px(ia), db = px(ib); let s = 0, m = 0, n = 0;
  for (let i = 0; i < da.length; i += 4) { let pm = 0; for (let k = 0; k < 3; k++) { const d = Math.abs(da[i + k] - db[i + k]); s += d; if (d > m) m = d; if (d > pm) pm = d; } if (pm > 40) n++; }
  return { mean: s / (w * h * 3), max: m, n40: n };
}, [u(a), u(b), [+x0, +y0, +x1, +y1]]);
console.log("IMGDIFF mean=" + r.mean.toFixed(3) + " max=" + r.max + " n40=" + r.n40); await br.close();
