// H67: velikost teček (vybrané body = oranžová) v PNG přes Chrome canvas. Args: box x0 y0 x1 y1, pak PNG soubory.
// Výstup: DOTS <soubor> n=<blobů> med=<medián max(w,h) px> max=<…>
const { chromium } = await import(process.env.PW || "playwright");
const { readFileSync } = await import("node:fs");
const [x0, y0, x1, y1, ...files] = process.argv.slice(2);
const br = await chromium.launch({ executablePath: process.env.CHROME }); const pg = await br.newPage();
for (const f of files) {
  const r = await pg.evaluate(async ([u, bx]) => {
    const im = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = u; });
    const w = Math.min(bx[2], im.width) - bx[0], h = Math.min(bx[3], im.height) - bx[1];
    const c = new OffscreenCanvas(w, h), x = c.getContext("2d"); x.drawImage(im, -bx[0], -bx[1]);
    const d = x.getImageData(0, 0, w, h).data, seen = new Uint8Array(w * h);
    const hit = (i) => d[4 * i] > 190 && d[4 * i + 1] > 70 && d[4 * i + 1] < 200 && d[4 * i + 2] < 90;
    const sizes = [];
    for (let i = 0; i < w * h; i++) {
      if (seen[i] || !hit(i)) continue;
      let mnx = 1e9, mny = 1e9, mxx = -1, mxy = -1, st = [i]; seen[i] = 1;
      while (st.length) { const j = st.pop(), px = j % w, py = (j / w) | 0;
        mnx = Math.min(mnx, px); mxx = Math.max(mxx, px); mny = Math.min(mny, py); mxy = Math.max(mxy, py);
        for (const k of [j - 1, j + 1, j - w, j + w]) if (k >= 0 && k < w * h && !seen[k] && Math.abs((k % w) - px) <= 1 && hit(k)) { seen[k] = 1; st.push(k); } }
      const s = Math.max(mxx - mnx + 1, mxy - mny + 1); if (s <= 40) sizes.push(s);
    }
    sizes.sort((a, b) => a - b);
    return { n: sizes.length, med: sizes.length ? sizes[sizes.length >> 1] : 0, max: sizes.length ? sizes[sizes.length - 1] : 0 };
  }, ["data:image/png;base64," + readFileSync(f).toString("base64"), [+x0, +y0, +x1, +y1]]);
  console.log(`DOTS ${f} n=${r.n} med=${r.med} max=${r.max}`);
}
await br.close();
