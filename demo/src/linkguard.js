/* S1 (22. 12.): anyone can send a link to this page. In the published build (not in dev, not under Playwright) test parameters are taken out
 * of the address before any other module reads it, so a link cannot start scripts, switch off the autosave or the two-tab guard, break
 * rendering or redirect Blender's folders. Must be main.js's FIRST import. Harmless switches (mp, ipad, full, lang, depthbias…) stay. */
const TEST_ONLY = ["auto", "tmpl", "soaksec", "soakmode", "soakscene", "tourpart", "autostart", "autosave", "env", "instguard", "pipethrow", "zstdfail", "memtop", "memstage", "updevery", "wgslsub", "piperec", "reglog", "passlog", "nocompute", "sw"];
if (typeof __RELEASE__ !== "undefined" && __RELEASE__ && !navigator.webdriver) {
  const u = new URL(location.href), n = [...u.searchParams.keys()].length;
  for (const k of TEST_ONLY) u.searchParams.delete(k);
  if ([...u.searchParams.keys()].length !== n) history.replaceState(history.state, "", u.href);
}
