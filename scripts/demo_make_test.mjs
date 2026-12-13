// L7: frames.json + JPEGs from demo_record_test.mjs -> demo.gif + demo.mp4 (960 px, drawn neutral browser frame with the real Pages URL).
// Loading phase is played LOADSPEED x faster; every frame duration is capped. node demo_make_test.mjs <framesdir> <outbase> [url]
const fs = await import("node:fs"); const cp = await import("node:child_process");
const [dir, outBase, url = "gglukyy.github.io/blender-pages/"] = process.argv.slice(2);
const FF = process.env.FFMPEG || "ffmpeg"; const LOADSPEED = +(process.env.LOADSPEED || 10), FPS = 14;
const { frames } = JSON.parse(fs.readFileSync(`${dir}/frames.json`, "utf8"));
/* resample to constant FPS on a "video clock" (loading compressed) → pick the latest captured frame at each tick */
const vt = []; let clock = 0;
for (let i = 0; i < frames.length; i++) { const dt = i ? Math.min(frames[i].t - frames[i - 1].t, 4) : 0; clock += dt / (frames[i].phase === "loading" ? LOADSPEED : 1); vt.push(clock); }
const list = []; let j = 0;
for (let t = 0; t <= clock; t += 1 / FPS) { while (j + 1 < frames.length && vt[j + 1] <= t) j++; list.push(frames[j].name); }
fs.writeFileSync(`${dir}/list.txt`, list.map((n) => `file '${n}'\nduration ${1 / FPS}`).join("\n") + `\nfile '${list.at(-1)}'\n`);
const font = "C\\:/Windows/Fonts/segoeui.ttf";
const vf = `scale=960:-2:flags=lanczos,pad=960:iw*0+ih+40:0:40:color=0x2b2b2b,` +
  `drawbox=x=14:y=15:w=10:h=10:color=0x666666:t=fill,drawbox=x=32:y=15:w=10:h=10:color=0x666666:t=fill,drawbox=x=50:y=15:w=10:h=10:color=0x666666:t=fill,` +
  `drawbox=x=84:y=7:w=640:h=26:color=0x1c1c1c:t=fill,drawtext=fontfile='${font}':text='${url}':fontcolor=0xd0d0d0:fontsize=15:x=98:y=12,` +
  `drawtext=fontfile='${font}':text='recorded on a PC, Chrome':fontcolor=0x888888:fontsize=13:x=w-210:y=13`;
const run = (a) => { const r = cp.spawnSync(FF, a, { encoding: "utf8" }); if (r.status) { console.log(r.stderr.slice(-800)); process.exit(1); } };
const base = ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", `${dir}/list.txt`];
run([...base, "-vf", vf + ",format=yuv420p", "-r", String(FPS), "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-movflags", "+faststart", `${outBase}.mp4`]);
run([...base, "-vf", vf + `,fps=${FPS},split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4`, `${outBase}.gif`]);
for (const e of ["mp4", "gif"]) console.log(`DEMO ${e} ${(fs.statSync(`${outBase}.${e}`).size / 1048576).toFixed(2)} MB`);
console.log(`DEMO video seconds ${clock.toFixed(1)}`);
