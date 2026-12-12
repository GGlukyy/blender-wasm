# STRATEGIE launche (pro Lukáše)

Fakta = z kódu/docs nebo s odkazem. Cílová čísla = **odhad**.
Co nevím = „TODO: ověřit".

## 1. Cíl soft launche
- Zjistit, jestli to lidé otevřou **na svém zařízení**.
- Sehnat bug reporty: zařízení + prohlížeč + kroky.
- Ověřit stahování (~70 MB první start) a zátěž hostingu.
- Pitch: **„Blender v prohlížeči, bez instalace."**
- Nepsat: „náhrada Blenderu", „lepší/rychlejší než -=S=-".

## 2. Kdo jsou uživatelé
- Studenti bez silného PC / bez práv instalovat.
- iPad + Pencil (testováno jen iPad Air M1, 8 GB).
- Chromebook / školní PC (Chrome má asi WebGPU i na ChromeOS — TODO: ověřit; **u nás netestováno**).
- Vývojáři (WebGPU, WASM) → bug reporty, hvězdy.

## 3. Úspěch (odhad)
- Soft: 10–30 testerů, ≥ 10 formulářů, ≥ 3 cizí zařízení, ≥ 5 bugů s kroky.
- Big: 1 000+ otevření za týden, 50+ hvězd (odhad, ne slib).
- Neúspěch = lidi odejdou na úvodní obrazovce → opravit úvodku, ne funkce.

## 4. Dvě fáze
**Soft (10–30 lidí)**
1. Odkaz + krátké video + formulář známým, škole, CZ/SK skupinám.
2. Cíleně: 3–5 lidí s iPadem, 3–5 se slabým PC / Chromebookem.
3. 1 týden sbírat → opravy (hlavní loop).
4. itch stránka jako Draft/Restricted — itch to dovoluje a takovou stránku lze sdílet odkazem (https://itch.io/docs/creators/quality-guidelines).

**Big (po opravách)**
1. **Nejdřív trademark úklid (sekce 6).** Bez něj ne.
2. Rozložit do 3–4 dnů: itch → r/webgpu, r/WebAssembly → r/blender → Show HN → sítě.
3. Být online ~6 h po každém postu a odpovídat (HN to přímo vyžaduje, viz KANALY).

## 5. Časová osa (odhad)
- Týden 0: jméno, video 30–60 s, formulář, trademark úklid (úkol pro hlavní loop).
- Týden 1: soft launch.
- Týden 2: top 5 bugů, go/no-go.
- Týden 3: big launch.
- Týden 4: ohlasy, poděkovat HeyPuter, případně PR upstream.

## 6. Trademark Blender — co smíme (TOP riziko)
Zdroje (oficiální):
- https://www.blender.org/about/trademark-policy/
- https://www.blender.org/about/logo/
- https://www.blender.org/news/reinforcing-the-blender-trademark-guidelines/

Pozor: blender.org blokuje automatické čtení (403). Text jsem ověřil přes výňatky z vyhledávače, ne celou stránku.
**→ Před big launchem si tyhle 3 stránky přečti sám v prohlížeči (10 min).**

**Smíme:**
- Psát v textu pravdivě: „unofficial port of Blender", „based on Blender".
- Odkázat na blender.org.
- Logo Blenderu **jen** jako odkaz na Blender / kredit, nezměněné, menší než naše značka.

**Nesmíme:**
- „Blender" v **názvu** produktu, appky, domény, firmy.
- Logo Blenderu jako **naše** logo / ikona appky.
- Blender zkracovat, upravovat, kombinovat s jinými slovy/obrázky.
- Budit dojem, že je to oficiální nebo schválené.
- Vše ostatní = jen s písemným svolením Blender Foundation.

**Postih:** BF píše, že u porušení jména **nemá v úmyslu** jít právně ani veřejně. Ale může odmítnout propagaci. Nespoléhat na to.

**Co dnes porušujeme (zjištěno v kódu 12. 12.):**
- Ikona appky = logo Blenderu: `demo/public/favicon.svg` (má i `<title>Blender</title>`), `apple-touch-icon.png`.
- Jméno appky na ploše iPadu = „Blender": `app.webmanifest` (`name` „Blender (web)", `short_name` „Blender"), `index.html` `apple-mobile-web-app-title`.
- Titulek stránky: „Blender Web — Online Blender in the Browser".
- Adresa: `gglukyy.github.io/blender-pages` (doména/cesta se jménem).
- itch: `ggluki.itch.io/blender-web-unofficial-test`.
- README: titulek „Blender Web", badge s `logo=blender`.
- Help menu v appce: „About Blender Web (unofficial)" (`main.js` CREDIT_PY).
- OK zůstává: Blender UI uvnitř (splash, menu) = samotný GPL program. Text „unofficial port of Blender" = OK.

→ Úklid = kód v `demo/` + nové repo/URL. **Není to docs práce → úkol pro hlavní loop** (viz REVIEW.md).

## 7. Další rizika
- **Hosting:** GitHub Pages = soft limit 100 GB/měsíc, web max 1 GB (https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).
  - Náš balík `out/pages` (11. 12.): iPad první start ≈ 68 MB (wasm 25,6 + assets 30,5 + WGSL cache 11,1 + js), PC ≈ 71 MB. Další starty z cache (service worker).
  - 100 GB / ~70 MB ≈ **1 400 prvních startů za měsíc**. Big launch to může přetáhnout.
  - Při překročení: GitHub „nemusí web servírovat" / pošle e-mail. Záloha: itch (HTML5 limit 500 MB, 1 000 souborů, 200 MB/soubor — https://itch.io/docs/creators/html5) nebo Cloudflare Pages (TODO: ověřit limity).
- **iPad paměť:** Blender na iPadu bere ~1,8 GB (Solid) až ~2,2 GB (Material Preview) (`docs/PAMET.md`). Testováno jen na 8GB iPadu. iPady se 4 GB pravděpodobně spadnou (odhad). Je tam HUD paměti + autosave.
- **WebGPU:** Safari jen iPadOS/macOS 26+. Chrome/Edge Win/Mac od 113 (ChromeOS: tabulka špatně čitelná, TODO: ověřit). Linux Chrome jen část GPU. Firefox Win 141+, Mac 145+/147+ (https://github.com/gpuweb/gpuweb/wiki/Implementation-Status). Firefox **netestováno** → nepsat „funguje ve Firefoxu".
- **Hlášky webu jsou česky:** bannery (autosave „Obnoveno z…", „Hrozí pád", „Aktualizováno", varování 2 karty), tooltipy lišty, volba „Plná verze (experimentální)". Pro EN publikum = problém. Úkol pro hlavní loop (přeložit/EN podle jazyka).
- **Chybí:** zvuk, Cycles na iPadu (jen v „Plné verzi (experimentální)"), překlady UI, Alembic/USD, motion tracking (`docs/INVENTURA.md`). Napsat předem, ať to nejsou „bugy".
- **Beta:** pořád se ladí. Psát „beta", ne „hotové".
- **Licence:** GPL → zdroják dostupný (`GGlukyy/blender`, `GGlukyy/blender-wasm`). Kredity `docs/THIRD_PARTY.md`.
- Bug, co dělá i desktop → hlásit Blenderu (`docs/UPSTREAM.md`).

## 8. Férové srovnání
**-=S=- (arshlevon/-S-)** — https://github.com/arshlevon/-S-
- Nativní iPad port Blenderu 5.3 přes Metal. Neoficiální, open source (GPL-3+), public beta.
- Instalace: TestFlight (teď nefunguje) nebo sideload `.ipa` (AltStore/SideStore/Sideloadly).
- Je rychlejší (tvoje měření: naše FPS nižší, 11. 12.).
- **My:** žádná instalace, žádný sideload, stejný odkaz na iPadu, PC, Macu, Chromebooku.
- **Oni:** rychlejší, nativní, bez limitu prohlížeče.
- Text: „Want native speed on iPad? Try -=S=-. Want zero install on any device? Try this."

**Desktop Blender**
- Vždy lepší: rychlost, paměť, zvuk, Cycles GPU, add-ony, stabilita.
- My = rychlý přístup, malé modely, škola, cizí PC. Ne náhrada.

**Další web porty**
- Originál: HeyPuter/blender-wasm (my jsme fork). Vždy zmínit.
- gessa-ai/blender-web: jiný WebGPU port, jen Chrome. Nepsat „první Blender v prohlížeči".

## 9. Co musíš udělat ty
- Rozhodnout jméno (REVIEW.md).
- Účty: itch (máš), Reddit (s historií — nový účet s odkazem vypadá jako spam), HN, Bluesky/Mastodon, YouTube.
- Natočit video/GIFy na iPadu (STRANKA.md).
- Založit Google Form (FEEDBACK_FORM.md), dát odkaz.
- Publikovat build (Publish = ty).
- Postovat sám, svým jménem. Agent nepostuje.
- Přečíst 3 trademark stránky (sekce 6).
- Volitelně: upstream bugy (`docs/UPSTREAM.md`).
