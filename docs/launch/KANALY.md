# KANÁLY — kam postovat (pro Lukáše)

Ověřeno 12. 12. (Opus). Pravidla se mění → **před postem si je přečti znovu.**
Reddit a devtalk se nedaly načíst (blokují roboty) → „TODO: ověřit".
Velikosti komunit: žádný zdroj jsem nenačetl → neuvádím.

Vždy:
- Nepostuj všude v 1 den.
- Řekni: „udělal jsem to já, neoficiální port".
- GIF/video nahoru, text krátce.
- Odpovídej na komentáře.

## itch.io
- Stránka: https://itch.io — soft: Draft/Restricted (lze sdílet odkazem), big: hlavní domov.
- Oznámení **jen** na boardu **Release Announcements**: https://itch.io/board/10022/release-announcements
  - Musí obsahovat: odkaz na itch stránku, krátké shrnutí, aspoň 1 obrázek/video.
  - Post „jen odkaz" = smazán. Self-promo „v rozumné míře".
- Jinde (komentáře, cizí komunity) reklama zakázána — pravidlo 5: https://itch.io/docs/general/community-rules
- Tagy jen relevantní. Platformu (Windows/Mac…) nevybírat — je to HTML5. https://itch.io/docs/creators/quality-guidelines
- Nepsat nereálné sliby (quality guidelines = „misleading").
- AI disclosure: itch chce označit generativní AI. Kód psaly AI agenty → **rozhodni, jak to označíš** (TODO: přečíst sekci AI Disclosure).
- HTML5 limity: 500 MB celkem, 1 000 souborů, 200 MB/soubor (https://itch.io/docs/creators/html5). Náš balík `out/pages` 11. 12.: 105 MB, 21 souborů → OK.
- SharedArrayBuffer: stránka o tom nic nepíše. Tvoje itch stránka už běží → v praxi OK (TODO: ověřit nastavení před big launchem).

## Reddit
Pravidla nenačtena (Reddit blokuje roboty) → **TODO: ověřit** sidebar + „Rules" každého subu.
- r/blender — https://www.reddit.com/r/blender/ — GIF/krátké video + 2 věty. Big.
- r/webgpu — https://www.reddit.com/r/webgpu/ — technický popis (WebGPU backend v C++, WGSL cache). Soft + big.
- r/WebAssembly — https://www.reddit.com/r/WebAssembly/ — velikost, vlákna, COOP/COEP. Big.
- r/ipad, r/iPadPro — https://www.reddit.com/r/ipad/ , https://www.reddit.com/r/iPadPro/ — video z iPadu s Pencil. Big, jen pokud pravidla dovolí self-promo.
- Nový účet s odkazem = často spam filtr (odhad z praxe, ne pravidlo).

## Blender Artists
- https://blenderartists.org
- FAQ: max **1 self-promo post týdně**, odpovědi ve vlastním vlákně se počítají (https://blenderartists.org/faq).
- Starší pravidlo (2018): komerční posty 1× měsíčně + „give back" (https://blenderartists.org/t/our-new-policy-on-commercial-posts/1131607). Zdarma „freebie" se taky může brát jako komerční. Které platí víc = nejasné → drž se přísnějšího.
- Sekce: TODO: ověřit (asi Works in Progress / news).
- Soft i big.

## devtalk.blender.org / projects.blender.org
- **Jen upstream bug reporty**, žádná propagace.
- Pravidla fóra: https://devtalk.blender.org/t/forum-rules/29170 — nenačteno (403), TODO: ověřit.
- Bugy se hlásí na https://projects.blender.org (Report a Bug) podle `docs/UPSTREAM.md`. Bug reprodukovat v **desktop** Blenderu, nezmiňovat web port.

## Hacker News — Show HN
- https://news.ycombinator.com/showhn.html
- Musí to jít vyzkoušet. Bez registrace. Žádná landing page.
- Musíš to dělat sám a **být u toho** na diskusi.
- Titulek začíná „Show HN:". Bez velkých písmen, vykřičníků, chvály.
- **Nežádat** kamarády o upvote/komentář (zakázáno).
- „Please don't put generated text in HN posts" (https://news.ycombinator.com/newsguidelines.html) → post a odpovědi piš **sám**, ne AI.
- Návrh titulku: `Show HN: <jméno> – Blender compiled to WebAssembly/WebGPU, runs on iPad Safari`
- První komentář: kdo jsi, co je originál (HeyPuter), co jsi přidal, limity.
- Big.

## Bluesky / Mastodon / X
- https://bsky.app , https://mastodon.social , https://x.com
- Hashtagy: #b3d #blender #webgpu #wasm.
- Pravidla instance Mastodonu: TODO: ověřit.
- GIF 10–15 s, 1 věta, odkaz. Soft (malý dosah) + big.

## YouTube Shorts / TikTok / Instagram Reels
- Svislé video 20–40 s z iPadu: „Blender v Safari na iPadu, bez instalace".
- Pravidla platforem: TODO: ověřit. Hlavně nic nepravdivého.
- Big.

## CZ/SK
- Skupiny Blender CZ/SK (Facebook/Discord): TODO: ověřit, které existují a žijí.
- Napiš adminovi předem.
- Česky, video + odkaz. **Nejlepší soft start.**

## Škola (MICHAEL)
- Zeptat se vyučujícího / IT.
- Krátká ukázka na hodině. Školní PC = hlavní cílovka.
- Soft.

## HeyPuter
- https://github.com/HeyPuter/blender-wasm
- Poděkovat, odkázat na originál (už v README).
- Po launchi: issue/diskuse s odkazem, ne spam. Případně PR (CLAUDE.md §2).
- Jejich Discord: TODO: ověřit.

## Trademark
Viz `STRATEGIE.md` sekce 6 (co smíme / nesmíme + co dnes porušujeme).
Bezpečná věta do všech postů:
> Unofficial port of the open-source Blender software to the web. Not affiliated with or endorsed by the Blender Foundation.

## Pořadí (doporučení)
1. Soft: CZ/SK skupiny + škola + známí → formulář.
2. Po opravách + trademark úklidu: itch → r/webgpu, r/WebAssembly → r/blender → Show HN (jiný den) → sítě/shorts.
3. Upstream bugy zvlášť, bez reklamy.
