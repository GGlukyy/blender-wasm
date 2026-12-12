# STRATEGIE launche — Blender v prohlížeči (pro Lukáše)

Fakta jsou z kódu/docs. Co nevím = "TODO: ověřit". Čísla cílů jsou můj odhad.

## 1. Cíl soft launche
- Zjistit, jestli to lidé reálně otevřou a zvládnou **na svém zařízení** (ne jen na tvém iPadu a PC).
- Sehnat reálné bug reporty (zařízení + prohlížeč + kroky), než půjdeme "nahlas".
- Ověřit zátěž (stahování ~desítky MB wasm, viz níže) a odezvu komunity.
- Poctivé sdělení: **"Blender v jakémkoli prohlížeči, bez instalace"** (ne "náhrada Blenderu", ne "lepší než nativní port").

## 2. Kdo jsou uživatelé
- Studenti bez silného PC (škola, notebook) — otevřou odkaz a modelují.
- Uživatelé iPadu (Air/Pro M1+, iPadOS 26+; Safari) s Pencil / Magic Keyboard.
- Chromebooky / školní PC bez práv instalovat (potřeba WebGPU: Chrome/Edge — TODO: ověřit na Chromebooku).
- Zvědaví vývojáři (WebGPU, WASM) — dobrý zdroj bug reportů a hvězdiček.

## 3. Co je úspěch (odhad čísel)
- Soft: 10–30 testerů, ≥ 10 vyplněných formulářů, ≥ 3 různá zařízení mimo tvoje, ≥ 5 nových reprodukovatelných bugů.
- Big: 1 000+ otevření první týden, 50+ GitHub hvězd, 1 recenze/video od cizího tvůrce (odhad, ne slib).
- Neúspěch = lidé odejdou na úvodní obrazovce (WebGPU chybí / pomalé stahování) → pak řešíme úvodku, ne funkce.

## 4. Plán ve 2 fázích
**Soft (10–30 lidí)**
1. Odkaz + krátké video + formulář (`FEEDBACK_FORM.md`) pošli známým: spolužáci, škola, Discord/skupiny CZ/SK.
2. Pozvi 3–5 lidí s iPadem a 3–5 s Chromebookem/slabým PC (cílený test).
3. 1 týden sbírat. Opravy podle formulářů (hlavní loop).
4. Itch.io stránka zatím jako "Draft/Restricted" nebo bez propagace (TODO: ověřit nastavení viditelnosti na itch).

**Big (po opravách)**
1. Přejmenovat (viz `STRANKA.md`, trademark!), nová stránka, GIFy, README.
2. Postupně, ne vše v jeden den: itch → Reddit (r/blender, r/webgpu, r/WebAssembly, r/ipad) → Show HN → sociální sítě.
3. Show HN a Reddit v úterý–čtvrtek přes den US času (odhad, zdroje se různí) a být online ~6 h na odpovědi.

## 5. Návrh časové osy (odhad)
- Týden 0: texty hotové (tyto dokumenty), video 30–60 s, formulář, přejmenování rozhodnuto.
- Týden 1: soft launch, sbírání, opravy.
- Týden 2: oprava top 5 bugů, rozhodnutí go/no-go.
- Týden 3: big launch (itch + Reddit + HN rozložit do 3–4 dnů).
- Týden 4: oprava ohlasů, poděkování HeyPuter, případně PR upstream.

## 6. Rizika
- **Trademark Blender:** v názvu produktu/domény/appky být nesmí (viz `STRANKA.md`, zdroj blender.org). Současná itch stránka `blender-web-unofficial-test` a README titulek "Blender Web" jsou přesně to, co policy zakazuje → před big launchem přejmenovat. Blender Foundation uvádí, že proti porušením nemá v úmyslu podnikat právní kroky, ale může odmítnout propagaci (https://www.blender.org/?p=94341) — nespoléhat na to.
- **Zátěž / bandwidth:** GitHub Pages má soft limity (TODO: ověřit aktuální čísla: 100 GB/měsíc, 1 GB velikost webu v dokumentaci GitHub Pages). Wasm je desítky MB a po 1. načtení je offline cache (service worker, `docs/ADR-O1b.md`). Při 1 000 uživatelů × ~50–100 MB (TODO: změřit z `manifest.json`) to může limit překročit → připravit Cloudflare Pages/R2 jako zálohu. Rozhodnutí = Lukáš + agent.
- **iPad Safari:** paměť (tab se zabije při těžké scéně — HUD paměti a autosave existují), WebGPU jen iPadOS 26+ (https://github.com/gpuweb/gpuweb/wiki/Implementation-Status), iPady s málo RAM nejsou testované (TODO: ověřit; testováno jen iPad Air M1).
- **Srovnání s -=S=- (nativní iOS port):** oni jsou nativní, my běžíme v prohlížeči. Nesoutěžit; pozice: bez instalace, bez App Store, funguje i na PC/Chromebooku. Nikdy nepsat, že jsme rychlejší (T8 testy to nedokazují: FPS na iPadu je nižší, Lukáš 11. 12.).
- **Chybějící věci:** žádný Cycles na iPadu (lean), žádný zvuk, jen anglické UI (`INVENTURA.md`) → napsat to na stránku předem, ať to nejsou "bugy".
- **Licence:** GPL → zdrojáky musí být dostupné (jsou: fork `GGlukyy/blender`), kredity v `THIRD_PARTY.md`.
- Bug "desktop to dělá taky" → hlásit Blenderu (`docs/UPSTREAM.md`), ne se omlouvat my.

## 7. Co musí udělat Lukáš sám
- Účty: itch.io (už je), Reddit (mít historii komentářů — nový účet s odkazem bývá označen jako spam), Hacker News, Bluesky/Mastodon, YouTube.
- Natočit video/GIFy na iPadu (seznam v `STRANKA.md`).
- Vytvořit Google Form podle `FEEDBACK_FORM.md` a vložit odkaz.
- Publikovat build (Pages/itch) — "Publish = Lukáš".
- Rozhodnout jméno.
- Postovat sám (vlastním jménem; agent nesmí postovat) a odpovídat v komentářích.
- Nahlásit upstream bugy (`docs/UPSTREAM.md`) pokud chce.
