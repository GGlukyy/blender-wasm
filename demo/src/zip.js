/* Many files as one download (a rendered image sequence is the only animation output of the iPad build): ZIP without compression,
 * images are compressed already. Every file becomes a Blob at once, so only one of them is in the JS heap at a time. */
const CRC = new Uint32Array(256).map((_, i) => { for (let k = 0; k < 8; k++) i = i & 1 ? 0xedb88320 ^ (i >>> 1) : i >>> 1; return i; });
const crc32 = (d) => { let c = -1; for (let i = 0; i < d.length; i++) c = CRC[(c ^ d[i]) & 255] ^ (c >>> 8); return ~c >>> 0; };

/* [{ name, read() → Uint8Array }] → Blob. onFile(i) before every file. */
export async function zipBlob(files, onFile) {
  const parts = [], dir = [], enc = new TextEncoder(), now = new Date();
  const time = now.getHours() << 11 | now.getMinutes() << 5 | now.getSeconds() >> 1, date = (now.getFullYear() - 1980) << 9 | (now.getMonth() + 1) << 5 | now.getDate();
  let off = 0, dirSize = 0;
  for (let i = 0; i < files.length; i++) {
    onFile?.(i); await new Promise((r) => setTimeout(r)); /* the page stays alive */
    const data = files[i].read(), name = enc.encode(files[i].name), crc = crc32(data);
    if (off + data.length > 0xf0000000 || i >= 65535) throw new Error("too much for one ZIP");
    const head = (central) => {
      const h = new DataView(new ArrayBuffer(central ? 46 : 30)); let p = 0;
      const u16 = (v) => { h.setUint16(p, v, true); p += 2; }, u32 = (v) => { h.setUint32(p, v, true); p += 4; };
      u32(central ? 0x02014b50 : 0x04034b50); if (central) u16(20); u16(20); u16(0x800); /* UTF-8 names */ u16(0); u16(time); u16(date);
      u32(crc); u32(data.length); u32(data.length); u16(name.length); u16(0); if (central) { u16(0); u16(0); u16(0); u32(0); u32(off); }
      return h.buffer;
    };
    dir.push(head(true), name); dirSize += 46 + name.length;
    parts.push(head(false), name, new Blob([data])); off += 30 + name.length + data.length;
  }
  const e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, dirSize, true); e.setUint32(16, off, true);
  return new Blob([...parts, ...dir, e.buffer], { type: "application/zip" });
}

/* Paths → names inside of the ZIP (without the common folder) and a name for the ZIP ("shot_0001.png"… → "shot.zip"). */
export function zipNames(paths) {
  const dirs = paths.map((p) => p.split("/").slice(0, -1)); let n = dirs[0].length;
  for (const d of dirs) { let i = 0; while (i < n && d[i] === dirs[0][i]) i++; n = i; }
  const names = paths.map((p) => p.split("/").slice(n).join("/")), base = names[0].split("/").pop().replace(/\d*\.[^.]*$/, "");
  const zip = base && names.every((x) => x.split("/").pop().startsWith(base)) ? base.replace(/[-_. ]+$/, "") : "";
  return { names, zip: (zip || (n > 1 && dirs[0][n - 1] !== "tmp" ? dirs[0][n - 1] : "blender_files")) + ".zip" };
}

/* Numbered files of one folder belong together: [{ path, size, … }] → [{ files: [...], label }] in the same order. */
export function sequences(files, min = 4) {
  const key = (p) => { const m = /^(.*?)(\d+)(\.[^./]+)$/.exec(p); return m && !m[1].includes("_autosave") ? m[1] + "\n" + m[3] : null; }, groups = new Map();
  for (const f of files) { const k = key(f.path); if (k) (groups.get(k) || groups.set(k, []).get(k)).push(f); }
  const out = [], done = new Set();
  for (const f of files) {
    const k = key(f.path), g = k && groups.get(k);
    if (!g || g.length < min) { out.push({ files: [f], label: f.path }); continue; }
    if (done.has(k)) continue; done.add(k);
    g.sort((a, b) => a.path.localeCompare(b.path, "en", { numeric: true }));
    out.push({ files: g, label: g[0].path + " … " + g[g.length - 1].path.split("/").pop() });
  }
  return out;
}
