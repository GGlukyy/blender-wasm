# REVIEW launch docs (Opus, 12. 12.)

Jen docs. Nic jsem nebuildil ani nespouštěl. Změny jen v `docs/launch/*`.

## Co jsem změnil a proč
- **STRATEGIE.md** přepsaná:
  - Nová sekce Trademark: co smíme / nesmíme, správné 3 URL (trademark-policy, logo, news post).
  - Seznam, **co dnes porušujeme** (z kódu): ikona = logo Blenderu, jméno na ploše „Blender", titulek stránky, URL `blender-pages`, itch slug, README, Help menu.
  - Hosting: skutečná čísla z `out/pages` (~68 MB iPad / ~71 MB PC první start) → 100 GB = ~1 400 prvních startů/měsíc.
  - RAM: ~1,8–2,2 GB na iPadu (`docs/PAMET.md`), testováno jen 8GB iPad.
  - WebGPU podpora podle gpuweb wiki (Firefox netestovaný → nepsat).
  - Férové srovnání: -=S=- (nativní, Metal, 5.3, beta, TestFlight teď nejde, sideload), desktop, HeyPuter, gessa.
  - Nové riziko: hlášky webu jsou česky.
- **KANALY.md** přepsaný na krátké bloky místo tabulky:
  - itch: board Release Announcements ověřen (URL + co musí post mít), HTML5 limity, náš balík 105 MB / 21 souborů = OK, AI disclosure.
  - HN: citovaná pravidla (být u toho, bez upvote proseb, **bez generovaného textu**).
  - Blender Artists: 1/týden (FAQ) vs 1/měsíc (2018) → drž se přísnějšího.
  - Reddit, devtalk: nenačteno → TODO: ověřit (neodhadoval jsem).
- **STRANKA.md**:
  - EN text: „Blender" jen v popisu, ne v nadpisu.
  - Přidáno: beta, ~70 MB, ~2 GB RAM, „slower than desktop and native apps", české hlášky.
  - Soukromí opraveno: žádná analytika/telemetrie v Pages buildu (ověřeno: `__RELEASE__`, žádný plausible v `out/pages/index.html`), **ale úvodní stránka tahá font z Google Fonts** → napsáno poctivě.
  - FAQ -=S=-: férově „je rychlejší, zkus ho".
  - Pořadí jmen + riziko záměny „Tabula".
  - Vyhozeno: zmínka o MCP (není launch feature).
- **PRUVODCE_DOTYK.md / _CZ.md**: Pencil přítlak+náklon (ověřeno `touch.js`), autosave se po pádu otevře sám (R1a), české texty hlášek, Cycles jen v plné verzi, „double-tap field" → „tap field".
- **FEEDBACK_FORM.md**: RAM do otázky 2, možnosti u otázky 16, vymyšlená verze „Chrome 150" pryč.

## Co Sonnet udělal špatně
- Trademark URL `?p=94341` místo skutečné; trademark policy „TODO" — existuje: https://www.blender.org/about/trademark-policy/
- **Přehlédl, že ikona appky je logo Blenderu** a jméno na ploše je „Blender" (největší trademark problém).
- Soukromí: tvrdil „files stay local" bez zmínky o Google Fonts.
- Nevšiml si, že web hlášky jsou česky → EN uživatel uvidí češtinu.
- Velikost stahování a RAM nechal „TODO", přitom jsou v repu.
- Citoval cizí blog (redship.io) jako zdroj Reddit pravidel → vyhozeno.
- Chyběla věta „pomalejší než nativní/desktop" a beta.
- Drobné: dotyková tabulka OK, kód lišty sedí (ověřeno `touch.js` řádky 653–760).

## Co jsem ověřit nemohl
- blender.org blokuje roboty (403) → trademark ověřen jen přes výňatky vyhledávače. **Přečti si to sám.**
- Reddit pravidla, devtalk pravidla, CZ/SK skupiny, HeyPuter Discord.
- Ochranné známky navržených jmen.

## Úkoly pro hlavní loop (kód, ne docs)
1. [prepared 12. 12., waits for name] `scripts/rename_brand.sh` (+ICON=1 = cube mark from `docs/launch/brand/`). Vlastní ikona + jméno: `favicon.svg`, `apple-touch-icon.png`, `app.webmanifest`, `index.html` title/apple title, Help menu text v `main.js`.
2. [done 12. 12., L2 `csen`, `?lang=`] EN verze hlášek webu (bannery, tooltipy lišty, „Plná verze"), podle `navigator.language`.
3. [done 12. 12., L3: Inter self-hosted] Roboto z Google Fonts → self-host (soukromí + offline).
4. [done 12. 12. except title = rename_brand] README: titulek, badge `logo=blender`, „5.3 alpha" → 5.3 (zkontrolovat).
5. Nové repo/URL pro Pages bez „blender".

## Rozhodni ty
1. **Jméno.** Polyslate / Tabula 3D / Wasmodel / vlastní.
   → Doporučuji **Polyslate** (bez kolize, krátké). Před tím: Google + itch + GitHub hledání.
2. **Datum.** → Soft launch **až po úkolech 1–2** nahoře (ikona+jméno, EN hlášky). Odhad: soft ~21. 12., big po Novém roce (lidi o svátcích míň čtou HN, odhad).
3. **Kanály pro soft.** → Škola + kamarádi + 1–2 CZ/SK Blender skupiny. Reddit/HN až v big.
4. **Formulář.** → Založ Google Form podle `FEEDBACK_FORM.md` (15 min), pošli odkaz agentovi → doplní `FEEDBACK_FORM_URL`.
5. **Kdo natočí video.** → **Ty**, na iPadu (Pencil + prsty musí být vidět; agent to neumí). 3 záběry v `STRANKA.md`. Nahrávání obrazovky iPadu + druhý telefon na ruce.
