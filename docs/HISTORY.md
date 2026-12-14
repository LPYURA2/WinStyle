# История контрольных точек
- WS-01: собственный PE32+ fixture, вызов функции Microsoft x64 ABI на Linux x86-64; 4/4. Встроенный доверенный образ без CRT, импортов и релокаций; копирование RW → RX. Это не sandbox, не запуск Windows-процесса. Не подменять fixture сторонними EXE.
- WS-02A: ограниченный статический Python-валидатор, 54/54, 26096 fuzz, два x64 launcher-файла setuptools прошли статический профиль; не запускались. Коды 0/1/2/3: статический профиль/отклонение/неверный вызов/неподдерживаемый профиль. Лимиты 64 МиБ файл, 256 МиБ образ, 96 секций, 65536 элементов, 4 МиБ строк импортов. Не проверены глубоко TLS, SEH, ресурсы, delay/bound import, CLR, load config, сертификаты; подпись не проверяется. PE32/ARM/DLL/драйверы/RWX и нестандартные выравнивания не поддержаны. Clang UBSan function дал ошибку на mapped foreign code, отдельно пройдено с отключением только function; GCC ASan/UBSan 4/4. Python не проверяется C-санитайзерами.
- WS-02A импорт: c2d3e86f7156a61893c8d8a3c650f85c20cc0091, CI 45906593876.
- WS-02B1: 665c67fbbdb6aa29c44a8bd636fbb1b4f2263483, CI 45906662294, 66/66 локально, layout без исполнения, 32 МиБ; fuzz layout отдельно не проводился.
- 27.11.2026: принятая лабораторная база WS-02B1 перенесена в main, создан единый индекс документации. Исторические полные журналы и оригинал DOCX ещё в локальном архиве WinStyle_WS02B1.zip; текстовые требования и ключевые результаты перенесены сюда.

- WS-02B2: 8ca2d310da0a9b737924518dd84684ac7915bb60, CI 45970337644 SUCCESS, 90/90; 26096 EXE + 14096 DLL fuzz; исправлены различия версий LLD/objdump. Принято в main. Следом WS-02B3. Полные исторические локальные журналы ещё не перенесены.

- WS-02B3: 6ec426bae707990780888dce8ec0a2fff5ed9040, CI 45972835515 SUCCESS, 114/114 и 52408 fuzz, реальная транзитивная цепочка DLL, forwarder и лимиты. Принятая лабораторная база; обычный циклический граф импортов отдельно не проверен. Следом WS-02B4.

- WS-02B4: 631551159c7bde8935ffdccf33d9f1b095c3857b, CI 45977376972 SUCCESS 137/137, 60553 fuzz, статическое связывание IAT и обычный цикл DLL. Сохранены архивные ветки A/B1/B2/B3; далее WS-03A.

- WS-03A: e705bd4166060a540fcccbe3a5240f26b60ce324, CI 45979039941 SUCCESS 143/143, 60553 прежних fuzz; trusted PE host probe, отдельный процесс и контролируемый сбой. WS-02B4 архивирован. Следом WS-03B.

- WS-03B: ea58d9a45b91cbce8aec96d18b3ab52f90192a0d, CI 45998261814 SUCCESS, 150/150, 60553 прежних fuzz, GetCurrentProcessId через IAT. WS-03A архивирован. Владелец назвал будущее обновление StyleOS «Протокол совместимости». Далее WS-03C.

- WS-03C: fa6fc63faa62b2a1c9cacd89fca085c034707609, CI 48413498516 SUCCESS 160/160, 60553 прежних fuzz, seccomp host leaf-probe; WS-03B архивирован. Далее WS-03D.

- WS-03D: 69d233d78847fff90bbb08bb6f363b50629d0087, CI 48414190736 SUCCESS 172/172, 60553 прежних fuzz; отдельный брокер GET_PID. WS-03C архивирован. Далее WS-03E.

- WS-03E: 8587e9f5fc3ac6ad9de52522b5057fd910de0756, CI 48415473743 SUCCESS 187/187, 80553 fuzz-входа/операции; модель событий и дескрипторов, IPC fuzz. WS-03D архивирован. Далее WS-03F.

- WS-03F: 4c8a312070cf4e57b1cb8196b11b8ec17cc5e245, CI 48416271278 SUCCESS 200/200, 80553 прежних fuzz; пять event API через IPC v2. WS-03E архивирован. Далее WS-04A.

- WS-04A: 721df8312c38c7f78ef6f9cd23d7184f5183fc7f, CI 48417089888 SUCCESS 217/217, 100553 fuzz-входа/операции; модель памяти и IPC v2 fuzz. WS-03F архивирован. Владелец определил порядок: первая самостоятельная версия до интеграции. Далее WS-04B.

- WS-04B: bf10cbcca0fee64340fa95c4e64d7ac43ce1ebb8, CI 48419763228 SUCCESS 225/225, 100553 прежних fuzz; memory API на собственном PE. WS-04A архивирован. Целевая матрица приложений уточнена владельцем. Далее WS-04C.

- WS-04C: f77cfe77b155cc56cd25ce09b5e5463803b7e5f0, CI 48421259650 SUCCESS 233/233, 100553 прежних fuzz; реальное исполнение собственных связанных EXE/DLL. WS-04B архивирован. Далее WS-04D.

- WS-04D: 1b9b132d3777d8517a1586ccc4b31737b84cc65f, CI 48496092912 SUCCESS 241/241, 100553 прежних fuzz; ограниченная dynamic DLL API. WS-04C архивирован. Далее WS-05A.

- WS-05A: ad8b738c90959c4a20d7404f772a91d16c40dfbd, CI 48497295354 SUCCESS 251/251, 100553 прежних fuzz; общие runtime modules и 12 API. Первоначальный CI 48497244291 failure, последующий исправленный SHA принят. WS-04D архивирован. Далее WS-05B.

- WS-05B: ef0daedac3e48ca19c0c5e2974a0618c4d17b9de, CI 48506454716 SUCCESS 259/259, 100553 прежних fuzz; контекст процесса. WS-05A архивирован. Владелец добавил DOOM как цель проверки. Далее WS-05C.

- WS-05C: 5d2d04380e04aaa273c9a954e1011fff61e4c3a2, CI 48507280359 SUCCESS 264/264, 100553 прежних fuzz; общий mapper и DLL lifecycle. WS-05B архивирован. Далее WS-05D.

- WS-05D: 7f750f6bd1e1fc9564f112e9c0c95fe8719e55c2, CI 48509279190 SUCCESS 270/270, 100553 прежних fuzz; TLS и реальные два host threads. WS-05C архивирован. Далее WS-05E.

- WS-05E: 723f88e6616037baaba883afa68426b49469516f, CI 48510257174 SUCCESS 275/275, 100553 прежних fuzz; restricted thread lifecycle. WS-05D архивирован. Владелец утвердил общую ФС, системный каталог WinStyle и обычные пользовательские файлы на доступных накопителях. Далее WS-06A.

- WS-06A: 8b810c9cfe3eb7de1a8b47e4cf525fabf1ed7571, CI 48511881661 SUCCESS 290/290, 110553 fuzz; real-file broker. WS-05E архивирован. Далее WS-06B.

- WS-06B: 37cde89db488ded5ce402ef089f49eb16ba23ba6, CI 48516061441 SUCCESS 298/298, 110553 fuzz; file IPC и собственный PE. WS-06A архивирован; ошибочный alias archive/ws06b сохранён, индекс уточнён. Далее WS-06C.

- WS-06C: 9c97971032e7bb9536614c472af4d89e8ab6baac, CI 48521522039 SUCCESS 309/309, 110553 fuzz; Unicode file API и автономный реестр. WS-06B архивирован как archive/ws06b-dfaa757. Далее WS-06D.

- WS-06D: 0de9ca3e37d4c0a14267925e0cea4703ba662627, CI 48526774614 SUCCESS 317/317, 110553 fuzz; registry API. WS-06C архивирован. Далее WS-07A.

- WS-07A: 3b0c0c6d74fda82c8bd7c797f2f0e068b672b978, CI 48527802599 SUCCESS 323/323, 110553 fuzz; combined file/registry services. WS-06D архивирован. Далее WS-07B.

- WS-07B: 83c51011a4f44ff756ad6224087d630a0111921a, CI 48532417862 SUCCESS 335/335, 120553 fuzz; headless window service. WS-07A архивирован. Далее WS-07C.

- WS-07C: 7134fc9c4287baa11f8f5e5620147d2689159415, CI 48557096899 SUCCESS 342/342, 120553 fuzz; restricted USER32/GDI32. WS-07B архивирован. Далее WS-07D.

- WS-07D: 4ce7ff9dcf4d4c743bbc2e24fb7afcaf6ba9214a, CI 48558380110 SUCCESS 347/347, 120553 fuzz; actual X11 presentation. WS-07C архивирован. Далее WS-07E.

- WS-07E: 90f10af2e197b0a8768cf00d26ab731616dca41b, CI 48559658899 SUCCESS 354/354, 120553 fuzz; raster blocks, PM_NOREMOVE. WS-07D архивирован. Далее WS-07F. Linux x86-64 как испытательная платформа.

- WS-07F: 4330676d38e57ac5c51d3f620b4d7df6ffb4d082, CI 48561507557 SUCCESS 360/360, 120553 fuzz; staged full frame. WS-07E архивирован. Далее WS-07G.

- WS-07G: bd99f1b1645323f31a451608fa0cbe5b500c493e, CI 48562840734 SUCCESS 365/365, 120553 fuzz; shared-memory frame. WS-07F архивирован. Далее WS-07H.

- WS-07H: 9cde48b2a5ed06586355a5398367c2fcc2af60d4, CI 48564333243 SUCCESS 370/370, 120553 fuzz; window classes and guest WndProc. WS-07G архивирован. Далее WS-07I.

- WS-07I: f7e6049d72432bab224f784d221d1511401ce191, CI 48650059433 SUCCESS 379/379, 120553 fuzz; window timers. WS-07H архивирован. Далее WS-08A.

- WS-08A: f940409978570b4fd4906669f752252ae5552b85, CI 48762034464 SUCCESS 389/389, 120553 fuzz; WINMM waveOut PCM capture. WS-07I архивирован. Далее WS-08B. Владелец уточнил: штатный звук StyleOS появится после фирменных функций на этапе интернета; интеграцию WinStyle не форсировать.

- WS-08B: 80afa02f41de06474fca65920f10bc9d4c8594e0, CI 48762847768 SUCCESS 399/399, 130553 fuzz; trusted PCM mixer/sink. WS-08A архивирован. Далее WS-09A, объединение runtime.

- WS-09A: 270af69b4d2c57159b5f710f2fbdda00d14c7357, CI 48763936205 SUCCESS 405/405, 130553 fuzz; unified file/registry/audio. WS-08B архивирован. Далее WS-09B. Владелец утвердил самостоятельные обновления WinStyle и обновление в составе глобального пакета StyleOS.

- WS-09B: d5c2aa0bb33ecea71ed64eb124a706bbbdac12ef, CI 48765767249 SUCCESS 411/411, 130553 fuzz; unified file/registry/audio/GUI. Initial missing selectors import fixed. WS-09A архивирован. Далее WS-09C.

- WS-09C: 6bc37d7e2d1d1f0fbcf2d0b329f7f9d56174eeac, CI 48766885064 SUCCESS 420/420, 130553 fuzz; unified memory/process. WS-09B архивирован. Далее WS-09D.

- WS-09D.1: 45bb802c3e4ab65eeb92624b53ff37c827c3734c, CI 49286422577 SUCCESS 432/432, 130553 fuzz. Unified event resources and bounded request budget. WS-09C restored to main and archived. ENGINEERING.md and WININT.md added. Next WS-09E.

- WS-09E: ef47e22228957de74f4f2426484fbdd012be0865, CI 49288648710 SUCCESS 438/438, 130553 fuzz. Fixed owned DLL lifecycle integrated. WS-09D.1 archived. Next WS-09F.

- WS-09F: 2ca0be4e940fff79b2a63a929738c2f00d5c71cf, CI 49319813271 SUCCESS 445/445, 130553 fuzz. Integrated two native TLS contexts. WS-09E archived. Owner added Blender and future accelerated graphics/game compatibility; GRAPHICS.md. Next WS-09G.

- WS-09G: 29bd4bc288ff6d11d9845286f3fa2be266d18914, CI 49321635613 SUCCESS 453/453, 130553 fuzz. Restricted thread lifecycle integrated. WS-09F archived. Next WS-10A load plan.

- WS-10A: 945b2de9372e885a01bc17e1e000f830201eef8c, CI 49324095488 SUCCESS 463/463, 130553 fuzz. Static load plan accepted. WS-09G archived. Next WS-10B.

- WS-10B: 2fbe180735d3fb53d13c9f907297fb792969cd96, CI 49326970306 SUCCESS 475/475, 130553 fuzz. Static API diagnostics accepted. WS-10A archived. Next WS-10C.

- WS-10C: 018a5daa354a3413191184e7dba25933aae46238, CI 49327837622 SUCCESS 483/483, 130553 fuzz. Unified preparation report and independent API contract. WS-10B archived. Next WS-10D.

- WS-10D: 130c5cc601780a917c9dc98438f0aaae3927886d, CI 49329027601 SUCCESS 494/494, 130553 fuzz. Static plan consistency verification accepted. WS-10C archived. Next WS-10E.

- WS-10E: 279c85933a37e39fd2f7226f9346de5310c5a7a6, CI 49330435483 SUCCESS 504/504, 130553 fuzz. Static inspection CLI accepted. WS-10D archived. Next WS-10F.

- WS-10F: e8c99b5ad912f2012a059c9e5c2ae5b854bcfeda, CI 49333073207 SUCCESS 511/511, 130553 fuzz. Unified laboratory interface accepted. WS-10E archived. Next WS-11A.

- WS-11A: 1545178e34eb4b6e3917a62929e4db9a4b0c1eef, CI 49334872636 SUCCESS 519/519, 130553 fuzz. Common host resource lifetime accepted. WS-10F archived. Next WS-11B.

- WS-11B: 83a77a5909f064838d8db2013ab868fcd67b9296, CI 49338522958 SUCCESS 527/527, 130553 fuzz. Common request routing accepted. WS-11A archived. Next WS-11C.

- WS-11C: 3396177e34b2918ebbfc11085b1a59b710230c30, CI 49340275089 SUCCESS 534/534, 130553 fuzz. Shared handle translations accepted. WS-11B archived. Next WS-11D.

- WS-11D: 71dd6eff30cd828ed9b21ac1a1cb39dbfd93fa1d, CI 49342626660 SUCCESS 541/541, 130553 fuzz. Independent C/Python wire contract accepted. WS-11C archived. Next WS-11E.

- WS-11E: 3d742c605e0a05f947bf1cc7ce39cdd5dba16e29, CI 49367806011 SUCCESS 548/548, 130553 fuzz. Shared native API binding registry accepted. WS-11D archived. Next WS-11F.
