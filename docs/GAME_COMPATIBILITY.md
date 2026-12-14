# Owner-requested game acceptance tests
Status at the start of Patch 089: no commercial title has been installed or played on Abo Rawya OS. The local execution environment has no Waydroid, adb, Wine, Steam, QEMU or GPU device. The last verified ISO is checkpoint 058, which does not include the later Android UI. Do not report a game as playable from package review, simulated command tests, or a generic Android emulator fixture.

| Title | Test route | Current OS result |
| --- | --- | --- |
| Genshin Impact | official Android client in Waydroid; official PC launcher/Wine as alternative | Not tested |
| Wuthering Waves (owner said Wizarding Waves) | Android client, Steam/Proton PC alternative | Not tested |
| Harry Potter: Magic Awakened | current officially supported NetEase region/client, Android; verify region/account eligibility | Not tested |
| PUBG Mobile | official Android client only on allowed emulator route; do not bypass emulator matchmaking or anti-cheat | Not tested |
| PUBG: BATTLEGROUNDS | Windows Steam title separately; respect anti-cheat | Not tested |
| Marvel Rivals | PC Steam/Proton; not an APK route | Not tested |
| Yu-Gi-Oh! Master Duel | Android and Steam/Proton | Not tested |
| Yu-Gi-Oh! Duel Links | Android and Steam/Proton | Not tested |

Acceptance per title/version and route: official package/launcher; actual install completed; game process and visible main screen; assets updated; permitted login; tutorial/practice/gameplay for at least 15 minutes; record FPS, frame time, RAM, GPU, crashes, audio, input, reconnect and exit. Record each stage separately. No anti-cheat bypass, spoofing, unauthorized builds or claims based on community reports alone. Use licensed assets and a permitted test account. Keep player credentials out of GitHub and evidence. Test one game at a time; confirm available disk space. Wuthering Waves Steam advertises 150 GB available storage as of this review; previous target hardware estimate was 100 GB free.

Patch 089 builds and signs a small self-authored Android app, validates it through Rawya's inspector, and attempts actual install/activity execution on a GitHub-hosted Android emulator. This is a baseline APK test, not Waydroid or a commercial game test. The same fixture can be tested on an explicitly configured Waydroid session with ADB connected to that session. Do not infer hardware performance from emulator evidence. Waydroid x86_64 does not natively run ARM-only binaries; NVIDIA and driver support must be checked, including whether the target machine has an available compatible integrated GPU. No automatic unofficial translation or anti-cheat modification.

References checked 2026-12-15:
- https://docs.waydro.id/usage/install-and-run-android-applications
- https://docs.waydro.id/faq/get-waydroid-to-work-through-a-vm
- https://store.steampowered.com/app/3513350/wuthering_waves/
- https://store.steampowered.com/app/2767030/Marvel_Rivals/
- https://store.steampowered.com/app/1449850/YuGiOh_Master_Duel/
- https://store.steampowered.com/app/601510/YuGiOh_Duel_Links/
- https://portkeygamessupport.wbgames.com/hc/en-us/articles/39930576073875-Harry-Potter-Magic-Awakened-Officially-Closing-in-the-Americas-Europe-and-Oceania-territories-on-October-29-2024

## Owner clarification — both editions must be tested independently
Mobile first where an official Android edition exists, followed by the actual Windows edition where offered. Never substitute one for the other, or treat PUBG Mobile as the PC edition of PUBG: BATTLEGROUNDS. Marvel Rivals is a PC/console test; do not use unofficial APKs. For Magic Awakened, check both the region-eligible official NetEase mobile client and the Loading Bay PC client where available. Record native licensed Windows baseline versus Rawya compatibility results separately, and label untested routes as such. Use a permitted test account and the publisher's official distribution. No real game playability demonstrated yet.

Wuthering Waves storage correction: Kuro's November 2026 v3.8 notice specifies 60 GB mobile and 100 GB PC available storage; Steam's separately listed PC requirement should be checked before installing that edition. These are free-space requirements, not APK download sizes. Install one game at a time.
Official publisher references:
- https://wutheringwaves.kurogames.com/en/main/news/detail/5705
- https://support.hoyoverse.com/hc/en-us/articles/52089402685593-What-are-the-system-requirements-to-play-Genshin-Impact
- https://store.loadingbay.com/detail?appid=21
- https://www.marvelrivals.com/m/news/20241205/40185_1198415.html
- https://www.konami.com/games/us/en/products/yugioh_masterduel/
- https://www.konami.com/games/us/en/products/yugioh_duel_links/
- https://www.gameloop.com/en/game/action/pubg-mobile-on-pc

Verified baseline 089: Android emulator run 49417747556 passed installation and actual Activity execution of a self-authored signed APK; artifact 16820078551. This did not use Waydroid or the Rawya ISO. Patch 090 adds actual Win64 PE execution through Wine using Rawya's existing launch plan/prefix. Its dedicated CI result remains pending and is not a commercial game test.
