# Ovládání dotykem a Apple Pencil (1 strana)

Pro iPad (Safari, iPadOS 26+). Neoficiální port, beta.

- **Pencil** = levé tlačítko myši (výběr, kreslení, sochání, gizmo). Přítlak a náklon fungují. Vznášení = pohyb myši.
- **1 prst táhne** = orbit. S **Shift** z lišty (zůstane zapnutý) = posun (pan).
- **1 prst klepnutí** = klik (výběr). **Dlouhé podržení 0,5 s** = pravé tlačítko (kontextové menu).
- **2 prsty** = posun + zoom zároveň (přesný poměr roztažení). Funguje i v UV, node editorech, Outlineru, časové ose.
- **Klepnutí 2 prsty** = Zpět (Undo). **Klepnutí 3 prsty** = Znovu (Redo). (Ověřeno na PC/simulaci, na reálném iPadu se doladí.)
- **Lišta kláves** dole: Esc, Enter, Tab, A G R S X Y Z, Del, 1 2 3, ⌂ (zobrazit vše), ↶ ↷, **Shift / Ctrl / Alt** (klepnutí = zapnuto, znovu = vypnuto). **⋯** = další klávesy (E, F, B, K, Space, **F2**, **F3**, 💾 Uložit). **📁** soubory, **⌨** klávesnice na obrazovce (psaní do polí, F3 hledání), **✕** schová lištu.
- **G / R / S / E / B / K z lišty**: lišta se podbarví modře a **jeden prst je touchpad** — táhni = změna, **klepnutí = potvrdit**, **Esc** = zrušit. Pencil: zvednutí = potvrdit.
- **Menu prstem**: táhni po položkách a pusť. Dlouhé menu posunuješ **2 prsty**.
- **Sochání / malování**: Pencil kreslí, prsty jen pohybují pohledem (žádné náhodné tahy). Začni s méně polygony.
- **Hardwarová klávesnice**: lišta se po první klávese schová do malé pilulky ⌨, klepnutím se vrátí.
- **Ukládání**: 💾 / Ctrl+S → stáhne se .blend do Souborů. Otevření: File ▸ Open. File ▸ Import a otevření obrázku rovnou otevře výběr souborů (jde vybrat i víc najednou). Obrázek jde i přetáhnout ze Souborů nebo Fotek: do 3D View = reference, do Shader Editoru = textura. Fotky HEIC se samy převedou na JPEG. Exporty a rendery se nabídnou ke stažení (jsou i v 📁). Add-on: přetáhni jeho `.zip` do Blenderu, nebo Preferences ▸ Add-ons ▸ Install from Disk. Autosave každých 30 s (`_autosave.blend` v 📁). Po pádu se práce otevře sama (banner „Restored from…", tlačítko Discard). Starší neotevřené zálohy: **File ▸ Restore autosave from …** (posledních 8). Červená lišta „The autosave does not work" = plné úložiště prohlížeče, klepni *Download a copy now*. Soubory jen v 📁 může Safari po 7 dnech bez návštěvy smazat (ne u aplikace na ploše), stáhni si je. Soukromé okno = bez autosave.
- **Aplikace**: Sdílet → *Přidat na plochu* = celá obrazovka + offline po prvním načtení.
- **Aktualizace**: sama, když nic neděláš. Práce se uloží a obnoví („✅ Updated"). Když máš hotový render nebo nestažený export, nejdřív se zeptá.
- **Dvě karty najednou** = varování (dvojnásobná paměť, hrozí pád). Zavři tu druhou.
- **Pád / „Out of memory"**: zavři kartu úplně a otevři znovu. Ukládej často.
- **Chybí**: zvuk, Cycles (jen „Plná verze (experimentální)" v ⚙ Nastavení na úvodní obrazovce), překlady UI.
- **Jazyk webu** (lišty, tlačítka, úvodní obrazovka): podle zařízení (čeština/slovenština → česky, jinak anglicky). Změna: ⚙ Nastavení na úvodní obrazovce, nebo `?lang=cs` / `?lang=en` na konec adresy (pamatuje se), `?lang=auto` = zpět podle zařízení.
- **Úvodní obrazovka ⚙ Nastavení**: *Spouštět automaticky* (příště se Blender spustí sám; 3 s je vidět tlačítko *Zastavit*; `?splash=1` vždy ukáže úvodní obrazovku; když Blender při startu spadne, samo se to vypne), jazyk stránky, na iPadu *Plná verze (experimentální)* + CJK fonty. ⓘ = build, místo v úložišti a *Vymazat data…*. Samotný Blender je jen anglicky.
- **Material Preview / Rendered**: při pohybu zrnité, po zastavení se obraz do 1–2 s vyčistí (16 vzorků, pak GPU odpočívá).
