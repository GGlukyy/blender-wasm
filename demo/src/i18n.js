/* L2 (12. 12.): language of the web-shell UI (banners, key bar, splash, dialogs; Blender's own UI is separate).
 * Czech/Slovak device → Czech, anything else → English. ?lang=cs|en overrides and is remembered (home-screen app
 * starts without the query); ?lang=auto forgets it. csen(cs, en) picks the string; elements with data-cs="…" get the Czech text on the splash. */
const _q = new URLSearchParams(location.search).get("lang");
let _saved = null;
try { if (_q === "cs" || _q === "en") localStorage.setItem("ui_lang", _q); else if (_q === "auto") localStorage.removeItem("ui_lang"); _saved = localStorage.getItem("ui_lang"); } catch (_) {}
export const LANG = _q === "cs" || _q === "en" ? _q : _saved === "cs" || _saved === "en" ? _saved : /^(cs|sk)\b/i.test(navigator.language || "") ? "cs" : "en";
export const csen = (cs, en) => (LANG === "cs" ? cs : en);
/* L6b: what the launcher's language select shows (remembered choice or "auto") */
export const LANG_PREF = _saved === "cs" || _saved === "en" ? _saved : "auto";
document.documentElement.lang = LANG;
export const applyStaticLang = () => {
  if (LANG !== "cs") return;
  document.querySelectorAll("[data-cs]").forEach((e) => { e.innerHTML = e.dataset.cs; });
  document.querySelectorAll("[data-cs-title]").forEach((e) => { e.title = e.dataset.csTitle; });
  document.querySelectorAll("[data-cs-aria]").forEach((e) => { e.setAttribute("aria-label", e.dataset.csAria); });
  document.querySelectorAll("[data-cs-href]").forEach((e) => { e.href = e.dataset.csHref; });
};
