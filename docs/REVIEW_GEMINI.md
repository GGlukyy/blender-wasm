1. Kritické chyby ukládání a práce se soubory

Uložení .blend do vybrané složky v Chrome/Edge (/mnt/…) soubor na disku vůbec nevytvoří ani nepřepíše — zůstane jen .blend@

Kde: LocalDirDirectory, localdir_lib.js
Proč: Blender při ukládání (BLO_write_file) nejdřív zapíše dočasný soubor scena.blend@, starý scena.blend přejmenuje na scena.blend1 a pak zavolá rename("scena.blend@", "scena.blend"). Jenže LocalDirDirectory dědí z MemoryDirectory a nepřetěžuje insertMove (rename) ani removeChild (smazání).
Dopad: Přejmenování proběhne jen v paměti WasmFS. Na skutečném disku uživatele zůstane ležet scena.blend@, zatímco scena.blend se na disku nikdy neobjeví (nebo v něm zůstanou stará data z doby před otevřením). Navíc LocalDirFile::filePath zůstane trvale "/scena.blend@", takže další Ctrl+S zapisuje přes createWritable({ keepExistingData: true }) s odloženým zavřením o 250 ms (scheduleFlush) do stejného souboru a může ho poškodit. Test localmount_test.mjs testoval jen čtení, nikdy zápis .blend.

.blend uložený na webu nejde otevřít na desktopu (H84 — platí i pro starší verze Blenderu)

Kde: C++ fork [dna_genfile.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/makesdna/intern/dna_genfile.cc#L260-L302) a [makesdna.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/makesdna/intern/makesdna.cc#L473-L480)
Proč: Na wasm32 mají pointery 4 B, ale int64_t/double zarovnání 8 B. Fork povolil implicitní zarovnání (sdna_align_up) při zápisu i čtení, ale desktopový Blender vyžaduje v DNA nulový implicitní padding.
Dopad: Desktop 5.3 soubor odmítne s "Invalid struct size in SDNA file". Pozor ale i na starší desktopové Blendery (4.x–5.2), kde tahle kontrola nebyla — ty by soubor otevřely, ale DNA_struct_reconstruct by četl položky za nezarovnaným pointerem posunuté o 4 bajty a potichu rozbil data scény.

Přetažení druhé složky v Safari/Firefox rozbije první připojenou složku

Kde: mountDropEntry
Proč: Konstanta DROP_MOUNT = 1 se recykluje (Module.geckoProviders[1] = provider). Když uživatel během jedné relace přetáhne druhou složku, uzly první složky /mnt/<prvni> v dcache WasmFS mají stále mountId = 1 a začnou číst soubory z druhé složky.
2. Co zbytečně žere RAM a brzdí Blender v prohlížeči

ProviderFile (/assets i drag & drop složky) nikdy neuvolní přečtené soubory z WASM RAM

Kde: ProviderFile::materialize a close, provider_read
Proč: WasmFS drží otevřené soubory trvale ve své dcache. Každý otevřený soubor z /assets (startup.blend, Python skripty, OCIO LUTy, HDRI, knihovny štětců, Geometry Nodes assety, 11MB CJK font) nebo z přetažené složky v Safari se zkopíruje do std::vector<uint8_t> buffer ve WASM haldě (při čtení dokonce krátce 2× přes _malloc + buffer.assign) a close() volá jen flush() — buffer nikdy nevyčistí. Na iPadu to postupně maže výhodu ?tardisk=1.

Soubory v /uploads zůstávají v RAM navždy a nahrané textury jsou v RAM 2×

Kde: showImportBar, pickSingleBlend / pickSingleBlendFS / drop, _pack_uploads
Proč: Každý otevřený .blend nebo importovaný model/textura se nakopíruje do /uploads (MEMFS = přímo ve WASM RAM) a po načtení se nikdy nesmaže. U textur navíc _pack_uploads() do 0,3 s zavolá im.pack(), takže textura zabírá RAM dvakrát (jednou zabalená v .blend v paměti, podruhé v /uploads).

Každý VertBuf, IndexBuf i GPU-only StorageBuf drží trvalou 100% kopii ve WASM CPU RAM

Kde: C++ fork [webgpu_storage_buffer.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/gpu/webgpu/webgpu_storage_buffer.cc#L48-L72), [webgpu_vertex_buffer.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/gpu/webgpu/webgpu_vertex_buffer.cc#L110-L147), [webgpu_index_buffer.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/gpu/webgpu/webgpu_index_buffer.cc#L47-L73)
Proč: WebGPUStorageBuf::ensure_buffer() alokuje nulovanou CPU kopii data_ i pro čistě GPU-only EEVEE/compute SSBO buffery a nahrává do nich nuly přes writeBuffer. Stejně tak VertBuf a IndexBuf po upload_data() nikdy neuvolní data_ (ani u statických trojúhelníkových meshů), jen kvůli CPU expanzi bodů v Edit Modu. Na iPadu se sdílenou pamětí CPU+GPU to zdvojnásobuje spotřebu geometrie a SSBO. (Navíc writeBuffer se velikostí zaokrouhluje na (size + 3) & ~3, což u lichého počtu 16bit indexů čte 2 B za koncem alokovaného data_.)

mallinfo() v každém snímku + záplava WGPU_STATS do DOMu vždy, když FPS klesne pod 40

Kde: C++ fork [webgpu_context.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/gpu/webgpu/webgpu_context.cc#L1718) ([ř. 1875–1909](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/gpu/webgpu/webgpu_context.cc#L1875-L1909)), appendConsoleLine, scan
Proč: present_backbuffer volá mallinfo() na každém snímku (i bez ?tel=1). V dlmalloc přitom mallinfo() zamyká globální zámek alokátoru (brzdí ostatní vlákna) a prochází všechny volné bloky 1GB haldy. (Mimochodem: právě volání mallinfo() v kombinaci s -sERROR_ON_UNDEFINED_SYMBOLS=0 je velmi pravděpodobný důvod, proč v BACKLOG.md nenaběhl test s -sMALLOC=mimalloc.)
Zároveň je natvrdo zapnuté ENV.WGPU_PERF = "1" a present_backbuffer vypisuje WGPU_STATS + WGPU_FLUSH_WHY do stderr při každém snímku s frame_ms > 25 ms (< 40 FPS). Na iPadu v Material Preview/Sculptu tak každý pomalejší snímek posílá 2 zprávy přes proxy na hlavní vlákno, vyrábí a maže <div> elementy ve skrytém #console-output a pouští ~30 regexů ve scan().

Duplikace 300–600KB WGSL shaderů v specCache + zbytečná režie WebGPU obalů

Kde: ovrPatch v main.js, C++ fork [creator.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/creator/creator.cc#L466-L567) a [webgpu_shader.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/gpu/webgpu/webgpu_shader.cc#L550-L590)
Proč:
specialize() skládá klíč do specCache (Map) jako desc.code + "\0" + JSON.stringify(consts) — pro každou variantu konstant tak kopíruje a navždy drží celý 300–600KB text shaderu jako klíč v paměti (místo WeakMap podle GPUShaderModule).
globalThis.__WGSL_CACHE__ drží všech 402 shaderů (~20 MB UTF-16 stringů v JS haldě workeru) navždy, včetně variant pro druhou platformu.
ovrPatch se přes nikdy neuvolněné Blob URL injektuje do všech 8–32 pthread workerů (WebGPU přitom používá jediný) a u každé createRenderPipeline zapíná pushErrorScope("validation") + popErrorScope().
V creator.cc běží i v produkci bez telemetrie na každém queue.submit onSubmittedWorkDone().then(...) (na PC s WGPU_BP=0 úplně zbytečně), neomezeně rostou mapy gst.hist/hbytes/thist a každou 1–2 s se volá Object.keys(WebGPU.Internals.jsObjects).length a posílá BroadcastChannel("blender-gpumem") nikomu.

~15 běžících polling timerů naprázdno (včetně skenování OPFS disku každých 0,5 s)

Kde: _export_watch, _open_tick, _import_assist, _cjk_tick, startMcp
Proč: I když je Blender úplně v klidu, každých 0,5 s _export_watch rekurzivně prochází (scandir + stat) /uploads (hloubka 3 — při nahrání složky se stovkami textur citelný zásek na hlavním vlákně), /opfs/home (synchronní mezivláknové volání do OPFS workeru) a os.getcwd(). K tomu běží mcp.js každých 0,5 s (i když MCP nikdo nepoužívá, plus při každém startu zapisuje blender_web_mcp.py do OPFS) a _cjk_tick na iPadu každou 1 s po celou relaci.

Dvojitá cache binárek na disku (sw.js + BIN_CACHE), závod kolem version.json a riziko 230MB leaku u H83

Kde: sw.js, __buildCheck, fetchZst, zstdDecode
Proč:
Na Pages buildu ukládá .wasm.zst, assets.tar.zst i font-cjk.woff2 jak sw.js (blender-web-offline), tak fetchZst (blender-bin-v1) — tedy 2× na disku (+ potřetí 64 MB rozbalený assets.tar v OPFS).
version.json není ve SKIP v sw.js, takže __buildCheck dostane ze SW starou verzi z cache a pustí stahování/rozbalování starého buildu dřív, než SW dokončí síťovou kontrolu.
U H83 (zstd_worker.js jako { type: "module" }, kterému withIso v sw.js přes new Response(...) vymaže response.url): když na iPadu zabere nový fallback zstdMain = true, čeká se 16 s na timeout a v hlavním vlákně zůstane trvale viset ~230 MB WASM paměti zstddec.

Další úniky RAM a produkční flagy

Únik Blobů v 📁 Soubory: Tlačítko ⬇ v openFiles (touch.js) nikdy nevolá URL.revokeObjectURL(a.href), takže každý stažený soubor zůstane viset v RAM tabu. (Stejně tak starší WebKit fallback v tarToDisk posílá 64MB bytes do workeru kopií bez transfer listu.)
Link flagy v produkci: .link53.sh i link_blender_release.sh linkují produkční build s -sASSERTIONS=1 -g2 -O1 (neminifikovaný blender.js a runtime kontroly na každém volání).
Mac Safari: Na Macu (maxTouchPoints === 0) dostane Safari POOL_N = 32 workerů a neomezený počet vláken (v PAMET.md ~1,3 GB jen na WebKit Malloc).
3. Chyby v rozhraní a ovládání Blenderu (kde to nebude fungovat podle očekávání)

Vkládání ze schránky (Paste) a Tab při psaní do polí na iPadu vůbec nefungují + ⌨ selhává v Text Editoru / 3D Textu

Kde: isEditableTarget a paste v main.js, showKeyboard a refocusCanvas v touch.js
Proč: Skrytý <input id="kbd-input"> pro iOS klávesnici není vyjmutý z isEditableTarget(document.activeElement) (vrací true!).
Dopad:
Když uživatel edituje v Blenderu textové/číselné pole (např. HEX barvu, název objektu) a dá na iPadu Vložit / Paste (nebo Cmd+V), paste listener v main.js se kvůli isEditableTarget ukončí a input listener v touch.js ignoruje inputType === "insertFromPaste" (i insertCompositionText) a text rovnou smaže (inp.value = ""). Paste na softwarové klávesnici neudělá vůbec nic.
Klávesa Tab nemá preventDefault(), takže místo přechodu na další souřadnici (X → Y → Z) odskočí fokus z #kbd-input pryč. Cmd+A / Cmd+C operují nad prázdným #kbd-input místo textu v Blenderu.
V Edit Modu 3D Textu, Text Editoru a Python konzoli vrací C++ blender_web_text_editing() nulu (hlídá jen UI tlačítka), takže po otevření klávesnice přes ⌨ ji jakýkoliv dotyk do plátna přes refocusCanvas okamžitě zavře.

Běžné modelovací nástroje na dotykovém iPadu (I, Ctrl+B, Shift+D, položky z menu) otáčejí pohledem místo úpravy

Kde: MODAL_CODES a press v touch.js
Proč: Trackpad režim jednoho prstu (modalArmed = true) se zapíná jen při klepnutí na 6 natvrdo vyjmenovaných kláves z lišty (G, R, S, E, B, K bez modifikátorů + Ctrl+R).
Dopad: Když uživatel na iPadu bez Pencilu spustí I (Inset Faces), Ctrl+B (Bevel), Shift+D (Duplicate), Alt+S (Shrink/Fatten) nebo jakýkoliv nástroj z horního či kontextového menu po dlouhém podržení (např. Extrude Faces / Bevel / Move), modalArmed zůstane false. Následné tažení jedním prstem pošle MMB (otáčení pohledu / přepínání osy) místo pohybu kurzoru. (Přitom C++ WindowManager přesně ví, zda na okně běží modální operátor, a mohl by to publikovat stejně jako g_web_gizmo_hot.)

V ortografickém pohledu (Numpad 1/3/7/5) v Solid Edit Modu se vybírají i zadní (zakryté) vrcholy skrz model

Kde: C++ fork [ED_mesh_web_occl.hh](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/editors/include/ED_mesh_web_occl.hh#L81-L105) a [view3d_select.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/source/blender/editors/space_view3d/view3d_select.cc#L4979-L4986)
Proč: Ve WebOccl::point_visible se počítá origin_world = co_world + to_eye * 1e-4f, kde to_eye není normalizovaný. V ortografickém pohledu leží start na clip_end (výchozích ~500–1000 m daleko), takže to_eye * 1e-4f posune začátek testovacího paprsku o 5 až 10 cm před vrchol!
Dopad: U menších assetů nebo tenčích částí modelu (< 10 cm) paprsek přeskočí přední stěnu a kliknutí / Box Select / Circle Select v ortografickém Solid pohledu vybírá i zadní stěnu skrz model (jako by byl zapnutý X-Ray). Navíc WebOccl ignoruje zakrytí jinými objekty ve scéně a u Circle Selectu (C) přestavuje celý BMBVHTree znovu při každém pohnutí myší.

Nahrání souboru pro Import ukáže falešnou hlášku „💾 Export hotový: ⬇ Stáhnout…“

Kde: _ew_scan vs. showImportBar
Proč: Export watcher hlídá i složku /uploads, do které ale sám web shell ukládá soubory nahrané uživatelem při Importu, drag & dropu nebo přes 📁. Hned po importu .obj/.fbx/.png tak vyskočí zelená lišta nabízející stažení souboru, který uživatel právě nahrál.

Rozbitý trackpad/kolečko (handleWheel) a nefunkční Cmd + klik na Macu / iPad Magic Keyboard

Kde: C++ fork [GHOST_SystemWeb.cc](https://github.com/GGlukyy/blender/blob/f67313b5521/intern/ghost/intern/GHOST_SystemWeb.cc#L426-L462), main.js
Proč a dopad:
GHOST_SystemWeb::handleWheel úplně ignoruje e->deltaX (horizontální posun v Timeline, Node Editoru nebo Outlineru vůbec nejde) a každý jemný pixelový posun trackpadu (deltaY = 1 px při 120 Hz) mění na celý skok zubového kolečka (±1), takže zoom i scrollování na trackpadu letí extrémně rychle.
Překlad Cmd → Ctrl v main.js spolkne samotný stisk MetaLeft/MetaRight, takže Cmd + klik myší/trackpadem dorazí do handleMouse bez ctrlKey (a metaKey C++ ignoruje). Na Macu/iPadu přitom Ctrl + klik systém mění na pravé tlačítko, takže uživatel přijde o Ctrl+LMB akce (extrude do kurzoru, odečítání výběru, přejmenování v Outlineru, řezání linků v Node Editoru).

Posunuté dotykové zóny při ?dpr=2 a synchronní blokování v GHOST_WindowWeb::getState()

Kde: inViewport v touch.js, fitCanvas v main.js, C++ fork [GHOST_WindowWeb.hh](https://github.com/GGlukyy/blender/blob/f67313b5521/intern/ghost/intern/GHOST_WindowWeb.hh#L167-L198)
Proč a dopad:
C++ wm_web_publish_viewports publikuje obdélníky 3D viewportů a otevřených menu v nativních pixelech (CSS px * __DPR__), ale inViewport() v touch.js je porovnává s nenásobenými CSS souřadnicemi e.clientX / e.clientY. Při ?dpr=1.5 nebo ?dpr=2 jsou dotykové oblasti mimo a tažení po menu/panelech otáčí 3D scénou.
GHOST_WindowWeb::getState() dělá při každém dotazu Blenderu synchronní mezivláknové volání MAIN_THREAD_EM_ASM_INT (render vlákno čeká na hlavní vlákno) a setState() nemá ošetřený případ, kdy prohlížeč nepodporuje requestFullscreen ani webkitRequestFullscreen (undefined.call vyhodí JS chybu).