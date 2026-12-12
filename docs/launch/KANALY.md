# KANÁLY — kam postovat (pro Lukáše)

Pravidla se mění; **před postem si přečti aktuální pravidla komunity**. Co jsem nenašel = "TODO: ověřit".
Univerzální pravidla: nepostuj všude v jeden den; odpovídej na komentáře; říkej otevřeně "to jsem udělal já / je to neoficiální port"; GIF/video nahoru, text krátce.

| Kanál | Odkaz | Pravidla self-promotion (zdroj) | Formát | Soft / Big |
|---|---|---|---|---|
| **itch.io** (Tools / Release Announcements) | https://itch.io | Komentáře a komunity nejsou na reklamu, pokud to prostor výslovně nedovoluje (https://itch.io/docs/general/community-rules). Nepoužívat nesouvisející tagy (https://itch.io/docs/creators/quality-guidelines). Oznámení = board Release Announcements (TODO: ověřit přesný název a pravidla boardu). | stránka s GIFy + embed/HTML5 | soft: stránka zatím nepropagovat; big: hlavní domov |
| **r/blender** | https://www.reddit.com/r/blender/ | TODO: ověřit (sidebar/wiki; nenašel jsem text). Obecně 90/10 pravidlo (https://redship.io/glossary/reddit-self-promotion-rules, třetí strana) — každý sub má vlastní pravidla. | GIF/krátké video + 2 věty; v komentáři odkaz | big (možná soft, když mody povolí) |
| **r/webgpu** | https://www.reddit.com/r/webgpu/ | TODO: ověřit | demo odkaz + technický popis (WebGPU backend, wasm) | soft + big |
| **r/WebAssembly** | https://www.reddit.com/r/WebAssembly/ | TODO: ověřit | technický popis, velikost, vlákna | big |
| **r/ipad, r/iPadPro** | https://www.reddit.com/r/ipad/ , https://www.reddit.com/r/iPadPro/ | TODO: ověřit (často omezují self-promo/appky) | video z iPadu s Pencil | big, po ověření pravidel |
| **Blender Artists** | https://blenderartists.org | FAQ: max 1 self-promo post týdně, odpovědi se počítají (https://blenderartists.org/faq). Komerční příspěvky: podmínky (https://blenderartists.org/t/our-new-policy-on-commercial-posts/1131607). Projekt je zdarma/GPL, ale pravidla si přečti. | téma ve "Works in Progress"/vhodné sekci (TODO: ověřit sekci), obrázky | soft i big |
| **devtalk.blender.org / projects.blender.org** | https://devtalk.blender.org , https://projects.blender.org | Jen na **upstream bug reporty** (ne propagace). Forum rules: https://devtalk.blender.org/t/forum-rules/29170 ; code of conduct https://developer.blender.org/docs/handbook/communication/code_of_conduct/ . Report se píše podle `docs/UPSTREAM.md` (#1, #7, #8, #9 hotové k vložení). | text, repro skript | kdykoli, bez zmínky o launchi |
| **Hacker News "Show HN"** | https://news.ycombinator.com/showhn.html | Show HN = něco, co si lidé mohou vyzkoušet; ne landing page/sign-up; titulek bez superlativů, neprosit o upvoty (https://news.ycombinator.com/newsguidelines.html, https://news.ycombinator.com/showhn.html; podrobnosti TODO: ověřit přímo na stránce). | titulek `Show HN: <jméno> – Blender in the browser (WebGPU/WASM), runs on iPad` + 1. komentář s technikou | big |
| **Bluesky / Mastodon / X** (#b3d, #blender, #webgpu, #wasm) | https://bsky.app , https://mastodon.social , https://x.com | Žádná zvláštní pravidla (TODO: ověřit pro konkrétní instanci Mastodonu) | GIF 10–15 s, 1 věta, odkaz | soft (malý dosah) + big |
| **YouTube Shorts / TikTok / Instagram Reels** | — | Platformní pravidla; hlavně neslibovat nic nepravdivého. TODO: ověřit | svislé video 20–40 s přímo z iPadu: "Blender na iPadu v Safari" | big |
| **CZ/SK skupiny** (Blender CZ/SK na Facebooku/Discordu, Blender.cz) | TODO: ověřit, které skupiny reálně existují a jsou aktivní | Číst pravidla skupiny, zeptat se admina předem | česky, video + odkaz | **soft (nejlepší start)** |
| **Škola (MICHAEL)** | interní | Zeptat se vyučujícího/správce IT; Chromebook/škola = hlavní cílovka | krátká ukázka na hodině | soft |
| **HeyPuter komunita** | https://github.com/HeyPuter/blender-wasm , https://github.com/HeyPuter | Slušnost: poděkovat, odkázat na original (GPL kredit povinný v README). Případně PR upstream (CLAUDE.md §2). TODO: ověřit jejich Discord/komunitu | issue/diskuze, ne spam | big (po launchi pošli odkaz) |

## Blender Foundation — název a logo (co je dovoleno)
Zdroje: https://www.blender.org/about/logo/ , https://www.blender.org/?p=94341 (Reinforcing the Blender Trademark Guidelines); plná policy: blender.org/about/trademark-policy (TODO: ověřit URL, otevřít a přečíst celou).
- Bez dotazu: zmínit Blender v textu pravdivě ("neoficiální port Blenderu"), odkázat na něj.
- Zakázáno: "Blender" v názvu produktu/appky/domény/firmy; naznačovat schválení; slovo/logo výraznější než vlastní název; modifikace/zkratka/slogan s ním.
- **Logo Blenderu nepoužívat** (pouze v krajních případech s výslovným svolením, a GPL se na logo/značku nevztahuje).
- Praktické důsledky: dnešní `blender-web-unofficial-test`, titulek README "Blender Web", odznaky s logem Blenderu (shields v README mají `logo=blender`!) → před big launchem pryč/přejmenovat.
- Formulace povolená v textu: "Unofficial port of the open-source Blender software to the web. Not affiliated with or endorsed by the Blender Foundation."

## Doporučené pořadí
1. CZ/SK skupiny + škola + známí (soft) → formulář.
2. Po opravách: itch → r/webgpu, r/WebAssembly → r/blender (jen když pravidla dovolí) → Show HN (jiný den) → sociální sítě/shorts.
3. Upstream bugy na projects.blender.org zvlášť a bez reklamy.
