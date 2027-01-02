# Progress
- 001–006: live Debian scaffold, cloud ISO build, QEMU userspace and firmware capture, KDE readiness and cleanup regression.
- Verified: ISO build 49328821589 and QEMU userspace 49331865365, KDE readiness 49331865563, BIOS/UEFI capture 49331865459 all succeeded. Capture success is not manual screenshot verification.
- 007: OS identity and Aurora wallpaper; static checks 49331889175 and branded ISO build 49331889147 succeeded. Subsequent runtime checks pending at last inspection.
- 008: Plymouth script theme with pulsing dots, original logo, generated raster assets, default live boot splash and initramfs integration. Three static tests added. Actual image build and visual rendering pending.
- Next: verify build and firmware screenshots; custom login screen (009), interactive desktop (010).
- 009: native SDDM Qt6 login theme, session selection and failed-login feedback. Static tests added; actual greeter render and authentication not yet verified.
- 010: native PyQt6 workspace with real Files, Browser and Settings launchers and application menu entry. Source checks added; runtime pending.
- 011: native floating clock, workspace shortcut, close button and KDE autostart; Wayland may constrain placement. Source tests added; runtime pending.
- 012: testable mascot physics model with screen boundaries, capped timestep, pause/reduced-motion and mood validation. Five behavioral tests added.
- 013: painted native mascot overlay with real timer-driven movement, pause, reduced-motion and launcher. KDE Wayland may restrict arbitrary window placement; runtime not verified.
- 014: working Qt collision playground tilts virtual icons on contact without modifying files, plus entry/re-entry tests. Actual KDE desktop icon integration remains outstanding.
- 015: real drag-and-drop local reader with explicit consent, text preview, Arabic UTF-8 and size/type guards. No AI summarization or Abshdy backend connection claimed.
- 016: reversible same-filesystem mascot trash with non-overwriting restore and regression tests; no permanent delete or cross-filesystem move.
- 017: native drag-and-drop trash UI with explicit confirmation and persistent restore list. Mascot eating animation not yet implemented.
- 018: mascot itself accepts local file drops and offers read/trash/cancel; each sensitive action still separately confirmed. Runtime pending.
- 019: atomic user preference persistence, validated motion/size/theme options, corrupt-file fallback, behavioral tests. UI integration next.
- 020: mascot size, speed, enabled flag, reduced-motion persistence and bubble enabled flag now used at startup; existing processes must be restarted to apply size/speed.
- 021: native customization control panel with actual persisted controls, reset and explicit application behavior. This is not yet the full Design Studio.
- 022: independent offscreen runtime test constructs and renders seven native Qt windows with isolated preferences/trash directories; actual CI result pending.
- 023: actual routing classifier for nine executable/package extensions with conservative fallback and tests. No runtime is installed or launched yet.
- 024: fixed the reproduced stale MascotState() source assertion; AST now requires a single constructor with velocity and motion configuration. Rerun pending.
- 025: checkpoint-triggered ISO builds preserve independent patch test workflows and avoid cancellation of dozens of queued full builds; checkpoint 025 requested. Per-patch unit checks still run.
- 026: detects installed runtime command availability without executing a selected file. VM availability means virsh executable only, not a licensed guest.
- 027: native drag/drop runtime inspector presents compatibility routes and availability, no silent execution; Qt smoke suite extended.
- 028: launch plan validates basic executable signatures for EXE/MSI/JAR/AppImage and builds argument arrays; not a security scanner or proof of compatibility.
- 029: creates deterministic separate Wine prefixes for selected paths; prefix isolation is configuration separation, not a security sandbox.
- 030: runtime window explicitly launches validated supported files via QProcess argument array after consent, detects missing commands, and uses separate Wine prefixes. No compatibility guarantee.
- 031: Wine and wine64 added to live build, documentation of missing 32-bit support and sandbox limits. Runtime installation and execution pending checkpoint build.
- 032: Java runtime package plus executable original Java fixture CI test via launch plan; ISO-level installation pending.
- Evidence for 032: static/unit run 49340027489 passed; executable Java fixture 49340027560 passed. Native Qt smoke for 030 passed (49339984158). ISO integration of the latest batch remains pending.
- 033: three independent QA jobs passed at 480cccd91a3c9b593a825dc788da8b1482ddc28b (run 49340933611); exact diff reviewed and promoted. Older patches remain subject to integrated verification.
- 034: native hub and handover; all three reviews passed at 408cab26aa05946f6595dccb76619f7670c0b41e (49342156007), promoted to main.
- 035: mascot reading/eating feedback; all three reviews passed at f939c12d7e1081a7f5d413b09ebdfacbc335856e (49342710946), promoted.
- 036: real UI captures and distinct mascot state evidence; three reviews passed at a64c2e0a9bcbfcc40980b1268ec388802aa4f285 (49346782537); artifact 16789087612 reviewed and promoted.
- 037: theme schema and three seed presets; triple review passed at 7524c9bd94ba88e25448ed9a0b5a1cb767487a5b (49347319882), promoted.
- 038: catalog, 25 persisted choices and shared intended behaviors; three reviews passed (49351165035); promoted to main.
- 039: all 25 procedural appearances rendered distinctly; three reviews passed (49353977942); promoted. Screenshot artifact 16791702328. Not final 3D artwork.
- 040: Mascot Studio selector; three reviews passed (49358770783), promoted. Restart mascot to apply saved appearance.
- 041: native adjustable home and recall; three reviews passed (49359560098), promoted. Food and sleep still decorative.
- 042: cursor proximity and gaze; three reviews passed (49360411474), promoted.
- 043: bounded cursor play; three reviews passed (49361804410), promoted.
- 044 candidate: virtual hunger, fullness, refillable food bowl and snack actions, busy guard, unit and Qt interaction tests. Session-only nutrition; no file deletion or purchase. QA pending. Integrated ISO timeout unresolved.
- 044: feeding basket and hunger state; triple review passed (49363208560), promoted.
- 045: repaired serial boot detection; all three gates passed (49363791604), promoted. Integrated checkpoint requested.
- 046: feeding choreography; all three gates passed (49367442876), promoted.
- ISO checkpoint 045: build 49367193368, userspace 49370411142, KDE 49370411069 and BIOS/UEFI 49370411093 all passed using the same build artifact 16800105060. Does not certify later patches or physical hardware.
- 047: sleep/wake; all three gates passed (49386150741), promoted.
- 048 candidate: successful real restore emits signal and triggers file-return animation; no animation on missing selection or failed restore. Qt fixture and screenshot. QA pending.
- 049 candidate: periodic breathing and blink with reduced motion. Independent QA pending; no promotion before preceding candidate passes.

- 050 candidate: bounded pointer-proximity depth lift and shadow. Independent QA pending; no promotion before preceding candidate passes.

- 051 candidate: developer tool inventory and fixed-command availability detection. Independent QA pending; no promotion before preceding candidate passes.

- 052 candidate: native Developer Studio with installed-tool launch controls. Independent QA pending; no promotion before preceding candidate passes.
- 053 candidate: validated user-programmable bounded companion behavior. Independent QA pending.

- 054 candidate: Behavior Studio controls with saved rules and native mascot integration. Independent QA pending.
- 055 candidate: apply three actual workspace layouts and palettes with persistent selection. Independent QA pending.

- 056 candidate: strict local custom theme storage with bounded JSON import and export. Independent QA pending.

- 057 candidate: workspace custom theme editor, JSON import/export, live application. Independent QA pending.

- 058 candidate: reversible workspace theme switch and integrated ISO checkpoint. Independent QA pending.
- 059 candidate: protect custom themes against silent overwrite and retain exact rollback snapshots. Three gates pending.

- 060 candidate: native live theme editor with validated color, layout and corner controls. Three gates pending.
- 061 candidate: workspace dock positions reflected in real launcher layout. Independent QA pending.

- 062 candidate: instant workspace app filtering without changing stored layout. Independent QA pending.
- 063 candidate: configurable workspace favorites stored and validated. Independent QA pending.

- 064 candidate: interactive dock favorites editor with apply and persistence. Independent QA pending.
- 059–064: all three reviews passed per candidate; main promoted through f9dbfa0a4cd1a0231a146c698417835b345aef37.
- 058 ISO build 49388443499 passed; downstream verification pending.

- 065 candidate: scrollable workspace for long app layouts on smaller screens. Independent QA pending.

- 066 candidate: visual color picker for editable theme palette. Independent QA pending.
- 067 candidate: top bubble uses selected palette with safe theme fallback. Independent QA pending.

- 068 candidate: top bubble expandable real application shortcuts. Independent QA pending.
- 065 verified, all three gates passed 49393639722. Original 066 failed due to missing closing parenthesis in theme editor; retry chain fixes syntax without counting a second patch. Original descendants superseded by retry chain.
- 066–068 retry candidates passed all three gates, runs 49394075052, 49394091239, 49394110014, promoted.
- ISO checkpoint 058 build 49388443499, QEMU 49391404458, KDE 49391404264 and firmware 49391404421 passed; later source is not in that ISO.

- 069 candidate: live cross-process bubble theme synchronization. Independent QA pending.

- 070 candidate: real Linux memory and uptime status in expanded bubble. Independent QA pending.
- 071 candidate: battery percentage and charging state from Linux power supply. Independent QA pending.

- 072 candidate: persistent configurable bubble opacity. Independent QA pending.
- 069–072: all gates passed, promoted through 072, run 49398122439.

- 073 candidate: validated runtime readiness and disabled invalid-file launch controls. Independent QA pending.

- 074 candidate: runtime process lifecycle with explicit stop and reusable launch controls. Independent QA pending.
- 075 candidate: bounded live application output and error console. Independent QA pending.

- 076 candidate: read-only Debian package metadata inspection without installation. Independent QA pending.
- 073–076: all three gates passed, promoted through 076; final run 49404851383.

- 077 candidate: read-only APK structure inspection with bounded archive metadata. Independent QA pending.

- 078 candidate: XAPK content review without extraction or automatic installation. Independent QA pending.
- 079 candidate: Waydroid readiness probe distinguishes installed tool from running session. Independent QA pending.

- 080 candidate: explicit APK installation action for configured Waydroid only. Independent QA pending.
- 077–080: all three gates passed, promoted through 080; final run 49406628141.

- 081 candidate: APK signature verification through optional apksigner with explicit trust status. Independent QA pending.

- 082 candidate: explicit Android desktop launch control for configured Waydroid sessions. Independent QA pending.
- 083 candidate: Android app list retrieval with bounded and validated package identifiers. Independent QA pending.

- 084 candidate: Android application manager with selected-app launch and refresh. Independent QA pending.
- 081–084: all three gates passed; promoted through 084, run 49409646094.

- 085 candidate: bundle APK verifier and test real apksigner rejection. Independent QA pending.

- 086 candidate: bounded XAPK single-APK export without overwrite or implicit installation. Independent QA pending.
- 087 candidate: explicit single-APK bundle export in Universal Runtime. Independent QA pending.

- 088 candidate: explicit Android session start and confirmed stop controls. Independent QA pending.
- 085–088 original candidates superseded: installing real apksigner exposes unsigned mock APK in old confirmation fixture; isolate mocked confirmation test from real negative cryptographic test. Retry without increasing patch count. Add CI timeout for regression.
- 087–088 retry candidates passed all three gates and promoted; runs 49412377458 and 49412482007.
- 089 candidate: owner game-compatibility acceptance matrix, self-authored signed APK builder, real Android emulator installation and activity check. Waydroid and all named commercial game tests remain unverified. Separate Android evidence workflow and triple QA pending.
- First Android evidence run 49417509419 failed before APK build: sdkmanager was absent. Hosted runner has KVM and 88 GB free. Retry provisions pinned official Android SDK tools with SHA256 validation. Fixture test now requires explicit ADB serial and does not clear device logs. No game test performed.
- 089 retry passed all three reviews (49417747578) and Android emulator actual signed APK install/activity execution (49417747556; artifact 16820078551), promoted. No Waydroid or commercial title tested.
- 090 candidate: real compiled Win64 PE execution via Rawya launch plan and Wine in hosted CI; separate mobile and PC game acceptance matrix updated. Triple and dedicated Windows evidence pending.
- 090 all three gates passed (49419893788), real Win64 Wine fixture passed (49419893951), promoted. No Windows guest or game test.
- 091 candidate: Windows Bridge lists existing local libvirt guests, explicitly starts or requests graceful shutdown after consent; native workspace launcher and screenshots. Owner requested optional background Windows; no guest installation or GPU assignment yet. QA pending.
- 091 verified: three gates passed 49423376816, promoted; main unit and Qt smoke also passed. Windows guest not booted.

- 092 candidate: open selected running local VM graphical console with virt-viewer. Independent QA pending.

- 093 candidate: bundle VM console clients and exercise real libvirt test-driver discovery. Independent QA pending.
- 094 candidate: read-only VM host readiness and GUI. Independent QA pending.
- 092–094 verified and promoted; runs 49471562010, 49471578859, 49471696004. Real libvirt test driver only, no Windows guest.

- 095 candidate: species-specific bounded procedural signature animations in live mascot. Independent QA pending.
- 096 candidate: animate species-specific signature preview in Mascot Studio. Independent QA pending.

- 097 candidate: distinct non-destructive system event policy for movie music privacy and gaming. Independent QA pending.
- 095–097 verified, promoted; exact QA runs 49480632383, 49480812765, 49480827465. Earlier connector error resolved.

- 098 candidate: fix frozen-mode movement, cursor reactions and idle painting. Independent QA pending.

- 099 candidate: manual activity modes and dark incognito mascot appearance. Independent QA pending.
- Retry 098–099: capture fixture stops the timer instead of setting user pause, so it can exercise actual motion under the stricter freeze policy. No additional patch count.
- 100 candidate: distinct procedural dances for existing species and stationary manual media modes. QA pending.
- 098 retry1–100 verified and promoted; QA 49483023467, 49483039037, 49483162036.

- 101 candidate: fix independent preference defaults and invalid UTF-8 recovery. Independent QA pending.

- 102 candidate: explicit opt-in asynchronous MPRIS playback detection without content capture. Independent QA pending.
- 103 candidate: auto-media cleanup/error handling and real subprocess fixture; QA pending.
- 101–103 verified and promoted, QA 49487609456, 49487629824, 49487823668.

- 104 candidate: keep companion awake during media unless manually asleep and retain activity safety flags. Independent QA pending.

- 105 candidate: validated local reference-sheet storage for each existing mascot and appearance. Independent QA pending.
- 106 candidate: reference import and preview UI; QA pending.
- 107 candidate: support JPEG reference sheets and explicit confirmed replacement. Independent QA pending.

- 108 candidate: checkpoint ISO build with source commit provenance and package manifest. Independent QA pending.
- Batch 059–108 complete, 108 verified at a7bb0230da401c1003509cf32ed68da48dd69274 (49488733057). Integrated ISO build 49488923132 pending. Batch 109–158 begins.

- 109 candidate: bundle local QEMU/libvirt engine and boot an actual disposable x86 guest in CI. Independent QA pending.

- 110 candidate: bounded guest resource planning with host memory and storage reserve. Independent QA pending.
- 111 candidate: resource estimate in Windows Bridge, negative UI cases; QA pending.
- 109–111 retry: first QEMU fixture rejected read-only block node (49491197480); use writable disposable temporary boot image instead. No physical disk touched. ISO 108 build 49488923132 succeeded, artifact 16855203247; downstream tests pending. Retry does not increase patch count.
- 109–111 retry1 verified and promoted, runs 49491547851, 49491565189, 49491582713. ISO 108 build and KDE passed; other boot evidence pending.

- 112 candidate: create new standalone QCOW2 disk with space reserve and atomic no-overwrite. Independent QA pending.

- 113 candidate: consent-gated new virtual disk creation from Windows Bridge. Independent QA pending.
- 114 candidate: read-only ISO9660 installer-media structural inspection and negative cases; QA pending.
- 112–114 verified and promoted, runs 49492220750, 49492237086, 49492432212. ISO 108 build, QEMU, KDE and BIOS/UEFI passed (49488923132, 49491226654, 49491226728, 49491226715).

- 115 candidate: installer ISO selection and read-only review in Windows Bridge. Independent QA pending.

- 116 candidate: read-only standalone QCOW2 inspection with backing and external data rejection. Independent QA pending.
- 117 candidate: virtual disk selection and read-only review UI. QA pending.

- 115–117 verified and promoted; QA runs 49493183288, 49493203112, 49493312704.
- 118 candidate: read-only matching OVMF firmware discovery in Windows Bridge readiness; tests for missing and mismatched pairs. QA pending; no VM definition or boot.

- 118 verified and promoted; triple QA 49493843799.
- 119 candidate: bounded swtpm TPM 2.0 capability probe in Windows Bridge; no guest state creation. QA pending.

- 119 verified and promoted; triple QA 49494104312.
- 120 candidate: Secure Boot firmware and matching enrolled-key template discovery, Windows Bridge status and negative tests. QA pending; enforcement not verified.

- 120 verified and promoted; triple QA 49494478442.
- 121 candidate: reviewable libvirt Q35 Windows XML with Secure Boot OVMF, TPM 2.0, SATA disk and read-only ISO, loopback console. QA pending; no guest defined or booted.

- 121 verified and promoted; triple QA 49495092555.
- 122 candidate: explicit consent to define new local libvirt guest, UUID verification and duplicate name rejection; mocked functional tests. Actual libvirt/QEMU Secure Boot and TPM boot evidence pending.

- 122 retry: serialize same-user Rawya guest creation using flock; external libvirt clients remain outside this lock. Original triple QA passed 49495434196. Retry QA pending.

- 122 retry verified and promoted; triple QA 49495682858.
- 123 candidate: real QEMU TCG + OVMF Secure Boot firmware + swtpm 2.0 smoke workflow with QMP and screenshot evidence. Signature enforcement and Windows boot not covered. Results pending.

- 123 verified and promoted: triple QA 49497280130; runtime 49497280363; artifact 16857288785.
- 124 candidate: disposable test certificate, signed/unsigned identical EFI probe, firmware SecureBoot/SetupMode checks and QEMU debug-exit evidence. Negative timeout is not explicit rejection status. QA pending.

- 124 retry: original smoke and triple QA passed (49497890857, 49497890623). Signed EFI loader calls firmware LoadImage on unsigned payload and emits distinct exit only for EFI_SECURITY_VIOLATION. Retry pending.
- 124 retry2: fix trailing blank line; instrument loader failure paths with distinct exit codes; previous signed boot passed, rejection timed out. No promotion pending fresh QA.
- 124 retry3: run 49500261880 returned signed=85, unsigned=101 (EFI_ACCESS_DENIED); triple QA 49500261759 passed. Accept explicit policy denial statuses only after same-loader signed positive control and SecureBoot/SetupMode checks. Fresh QA pending.
- 124 promoted: 49503789330 explicit EFI_ACCESS_DENIED and signed control passed; triple QA 49503789224 passed.
- 125 candidate: Windows ISO validation and negative fixture tests; actual licensed media boot pending.
- 125 retry: media QA 49513506028 and triple QA 49513506011 passed. Added manual official ISO runtime workflow and QMP screenshot capture. Real ISO and visual boot verification pending.
- 125 retry2: automatic push runtime workflow, repository variable URL, published English x64 SHA256 default. Real ISO URL and boot evidence remain pending.
- 125 retry3: public Microsoft evaluation link discovery and CI evidence; registration is not automated. Matching publisher digest and actual boot still required.
- 125 retry4: discovery run 49516105038 passed; official EN-US Enterprise 26H2 link and matching published KB5130867 digest pinned. Automatic download with checked redirects. Runtime evidence pending.
- 125 retry5: run 49516420984 downloaded 8225329152 bytes from Microsoft and passed digest comparison, failed installer file listing. Switch to UDF-aware 7z with exact normalized paths. Fresh runtime pending.
- 125 retry6: runtime 49517683443 passed media and QMP checks but artifact 16865909825 screenshot shows CD prompt timeout and no bootable option. Send initial Enter via QMP, extend capture to six minutes. Visual approval remains mandatory.
- 125 retry7: run 49518920034 passed runtime but all twelve screenshots after initial firmware were black. Prefer KVM when accessible, retain TCG fallback, explicitly use standard VGA and extend capture to 15 minutes. Visual gate remains pending.
- 125 verified and promoted: triple QA 49521535112, runtime 49521535353, artifact 16871801742. All 30 frames visually show Windows 11 language setup; KVM confirmed. No installation performed.
- 126 candidate: capture before and after a single Enter on installer language screen, to verify guest input and next setup page. Visual and triple QA pending; no installation consent or disk selection.
- 126 verified and promoted: triple QA 49529388878, runtime 49529389099, artifact 16877492104; visual before/after confirms language to keyboard settings transition.
- 127 candidate: advance from keyboard settings to setup options and capture evidence without accepting terms or selecting a disk. Triple QA and visual runtime pending.
- 127 verified: triple QA 49538626004 and runtime 49538626472; artifact 16879313919 visually confirms Select setup option, deletion consent unchecked. Promoted.
- 128 candidate: quick 180-second capture profile for interaction testing, full 900-second default retained for stability; schedule unit tests and visual gate pending.
- 128 promoted: triple QA 49543726153 and runtime 49543726142 succeeded; artifact 16882026448. Automated success alone does not establish screen semantics.
- 129 candidate: reject missing, malformed or identical transition screenshots; record SHA256 evidence. Human visual review still required. QA pending.

- 130 candidate: validate QEMU P6 header, bounded dimensions and exact raster length; negative fixtures and runtime QA pending.

- 129/130 evidence: 130 promoted at b484b36f89659f59f7214ac7bac7784bb1580e8b; triple QA 49576513840 and Windows runtime 49576513899 passed. Artifact 16899985003 archive SHA256 matches metadata; all three 1280x800 screenshots match QMP hashes; visual review confirms language, keyboard, and setup selection with deletion consent unchecked. No installation completed.
- 131 candidate: reject duplicate pixel content even with different valid P6 header spacing; retain raw file hashes, add negative fixture and runtime gate. QA pending. Owner app/security/gaming requirements tracked in issue #1.

- 131 verified and promoted at ca43598a7d850554991c2def509bfdad657cb643; triple QA 49581209566 passed after transient apt 403 retry, runtime 49581209587 passed. Artifact 16900666624 archive digest and all QMP screenshot hashes verified; 1280x800 visual evidence confirms the three installer pages, deletion consent unchecked.
- 132 candidate: begin Issue #1 EXE launch routing with bounded read-only PE architecture and executable-kind inspection. Reject malformed, unsupported, truncated and nonregular files; no execution or malware-safety claim. Unit and regression QA pending. UI and routing remain subsequent work.

- 132 retry1: initial QA 49583605753 failed on directory rejection because fdopen raised before fstat. Validate descriptor before fdopen, close it on rejection; keep all negative tests. Fresh triple QA required.

- 132 retry1 verified and promoted at 5e850210cd2eae27a9b9d5b88a8fcc17d1e98903; all three QA jobs passed in 49583925107.
- 133 candidate: read-only EXE engine recommendation based on PE architecture, explicit trust/game flags and runtime tool availability; unknown trust defaults to VM review or block. No launch, sandbox verification or UI enforcement in this patch; existing launch path unchanged. New positive and negative tests. Fresh triple QA pending.

- 133 verified and promoted at af64f68958eb65d22a81ca559a5407c5fd7b4c0d; all three QA jobs succeeded in 49584641338.
- 134 candidate: integrate EXE engine recommendations into RuntimeWindow, explicit trust and game selection reset on each file selection, block direct execution unless Wine review is recommended, preserve confirmation and recheck route before launch. Qt tests cover unknown trust, declined consent, game recommendation and invalid replacement. VM/Proton launch remains unimplemented; Wine is not a sandbox; no file-content identity binding or OS-wide enforcement yet. Fresh triple QA pending.

- 134 verified and promoted at 6dde0033cada9d181d58043cdd3eb45b0a2cdda4; all three QA jobs passed in 49585635818.
- 135 candidate: bound EXE review to SHA256 and file metadata, refuse changed content before/after consent and immediately before process start; 512 MiB review limit, reject nonregular files and symlinks. Unit tests and Qt confirmation-change regression added. Hashing is synchronous; pathname execution still has a residual race and no sandbox is provided. Fresh triple QA pending.

- 135 retry1: QA 49587191628 passed source/functional and failed Qt regression because policy denial cleared unchanged file identity. Preserve identity only when fresh verification succeeds; invalidate identity and clear trust when the file changed or is unreadable. Existing regression tests retained. Fresh triple QA pending.

- 135 retry1 verified and promoted at 981d2c2b9f4d5116b26e535e219118a1ba9e7984; triple QA 49590101986 succeeded.
- 136 candidate: copy reviewed EXE into a private temporary directory (0700, file 0400), compare source metadata and copied SHA256, pass staged pathname to Wine after explicit consent, clean up on failure/direct child exit. Tests cover original replacement, permissions, rejection and Qt argument integration. No same-UID isolation, malware scan, companion-DLL staging or guarantee for applications requiring files beside their original EXE; detached Wine children may need a later lifetime-management improvement. Fresh triple QA pending.

- 136 verified and promoted at cb808b68ae503d799aca2ee8164e5f45ee2cc5e6; triple QA 49591129483 succeeded.
- 137 candidate: local ClamAV preflight on the exact reviewed private EXE copy, after consent and before Wine launch. Reject detection, scan-limit/encryption alerts, missing engine/database, timeout, ambiguous result or changed copy; no bypass in this path. Add clamav/freshclam packages, unit and Qt gate tests, and real ClamAV fixture using a harmless local signature in regression CI. This is an initial Security Center integration, not a complete real-time antivirus/dashboard; synchronous scan may block UI temporarily, and current protection does not cover other runtime paths. No production signature freshness guarantee or same-UID sandbox yet. Fresh triple QA pending.

- 137 verified and promoted at a7fe8bce37f54322aade63b52dc0a2a130851203; triple QA 49595809038 succeeded, including actual ClamAV local-signature detection/negative fixture, 134 unit and 61 Qt tests.
- 138 candidate: consent-gated Windows VM transfer route in Universal Runtime; scan reviewed EXE, build single-file read-only ISO with xorriso, verify extracted APP.EXE hash, atomically publish without overwrite. User manually attaches the ISO read-only to a separately licensed, disposable guest and runs APP.EXE there. No automatic attachment, guest launch, guest isolation verification, shared host folders or clipboard; no guest execution tested. Real ClamAV/xorriso fixture, unit tests and Qt consent regression added. Fresh triple QA pending.

- 138 verified and promoted at 0b6e0b2ac6163517f725f3b40b62a69e26a646b7. Run 49620177804 succeeded on retry after unrelated Microsoft apt HTTP 403; 136 unit tests, 62 Qt tests, actual ClamAV and xorriso transfer ISO creation/extraction verified.
- 139 candidate: optional installed Proton integration through umu-run. Require trusted EXE/game choice and explicit local Proton installation selection, final consent, SHA256-matched private staged EXE and successful ClamAV scan before launch. Separate game prefix, fixed argument vector and cleared inherited compatibility/injection overrides; automatic protonfixes and runtime updates disabled. UMU may still need initial runtime downloads; not a network sandbox. No automatic install of UMU/Proton; installed tools must be trusted by user. Single-file staging does not cover adjacent game assets, multi-file games, DRM or anti-cheat compatibility. Unit subprocess fixture and Qt mocked launch tests added; actual Proton game and GPU performance not tested. Fresh triple QA pending. Reference: https://github.com/Open-Wine-Components/umu-launcher/blob/main/docs/umu.1.scd

- 139 verified and promoted at 8d53112117c0f97af4327367a4ef77d3cee27973; triple QA 49649457418 succeeded (138 unit and 63 Qt tests, launcher argument fixture, real ClamAV and xorriso regressions). Real Proton gameplay remains unverified.
- 140 candidate: shared freedesktop Open With handler for EXE review in Dolphin and Nemo, English/Arabic label, single absolute local EXE only, no auto-run, no default association override. Nemo and desktop-file-utils added to the package recipe. Unit and Qt review-entry tests added. Actual installed file-manager menu, ISO package installation and per-user default file manager selection still need integration tests/work. Fresh triple QA pending.

- 140 verified and promoted at 5ac1bf3527b501d4d0c6ef1d05c7f8fde2a7984e; triple QA 49651077274 succeeded, 140 unit and 64 Qt tests plus actual ClamAV and transfer ISO regressions.
- 141 candidate: explicit Dolphin/Nemo choice in Design Studio settings, installed desktop handler checks, regular-user xdg-mime directory association with query verification, and persisted choice in Rawya preferences after success. No Nemo desktop takeover or automatic association change on reset. Tests cover persistence, rejected requests and Qt consent. Actual KDE/Nemo session association, first-run previews and dock/mascot routing are not yet verified/implemented here. If preference save fails after association succeeds the two settings may differ; external changes can also diverge. Fresh triple QA pending.

- 141 verified and promoted at 44c68bedd6d1f86ffa233871a2b08e6cf2496a79; triple QA 49664261541 succeeded, 142 unit and 65 Qt tests, real ClamAV and xorriso regressions.
- 142 candidate: shared validated Dolphin/Nemo launch plan with Nemo --no-desktop, reload saved choice at each launch in Workspace, Dock, Top Bubble and mascot context menu. No silent fallback when selected manager cannot launch. Unit and Qt tests cover both choices, live preference changes and failed launches. Actual desktop session launches and first-run chooser remain unverified; this does not change the system MIME association beyond Patch 141. Fresh triple QA pending.

- 142 verified and promoted at 0857bbb9d7ba6b72cf1c80c0e6e0fedf06741af4; triple QA 49668863324 succeeded, 143 unit and 66 Qt tests, real ClamAV and xorriso regressions.
- 143 candidate: optional first-workspace file manager chooser, installed-manager detection, explicit apply and verified default association, postpone without modifying defaults or keep existing settings and suppress prompt; per-user setup completion persisted, Settings also marks completion on successful explicit default change. Qt coverage for choices, failure and postponement. Runs when Workspace is first opened, not during OS installer. Existing profiles without a completion flag see the chooser once; visual previews and installed-session validation remain later work. Fresh triple QA pending.

- 143 verified and promoted at c4220fee0d9489d77c148b7e8bb1affca4654d2c; triple QA 49674940590 succeeded, 143 unit and 67 Qt tests, actual ClamAV and xorriso regressions.
- 144 candidate: side-by-side illustrative Dolphin/Nemo preview cards (explicitly not native screenshots), optional real installed manager launch at Home without changing default, disabled preview if absent, Nemo --no-desktop preserved, comparison accessible from Settings. Added Qt render and launch-contract tests and actual comparison widget screenshot capture to CI. Native manager appearance and launch in installed desktop session remain unverified; candidate triple QA pending.

- 144 verified and promoted at 7d4c5d05bb4456993db6d92a1e2608f8cfe4f4f7; triple QA 49676392739 succeeded, 143 unit and 68 Qt tests, UI evidence artifact 16944541609 uploaded. Artifact contents not independently inspected.
- 145 candidate: regression installs real Dolphin/Nemo and runs each via the production file-manager launch plan in disposable Xvfb/D-Bus sessions with a temporary fixture folder and isolated user configuration. Require visible correct-class window displaying the fixture folder title, capture native PNG, check dimensions/color diversity, publish screenshots and logs. No host association changes or desktop takeover. Ubuntu CI graphical session is not the Rawya ISO or physical KDE session. Fresh triple QA pending; native launches and images are not yet verified.

- 145 verified and promoted at 210a812b39bd76d7635dc1f95053c1ff11350f03; triple QA 49677428285 succeeded, 143 unit and 68 Qt tests, both native manager windows captured at 900x600. Native artifact 16944256510 SHA256 matched GitHub digest; both PNGs visually inspected: expected fixture files visible, Nemo icons visible, Dolphin folder icons missing in isolated runner (null pixmap warnings). No installed Rawya desktop claim.
- 146 candidate: run actual xdg-mime association switches for both installed managers inside isolated user configuration, verify real queried handler and persisted Rawya choice before native window launch. Add Breeze/hicolor icon themes to CI and ISO recipe to address missing icons; visual recheck required, no guarantee icon problem is fixed. No host default changes, no actual KDE/Rawya ISO integrated session yet. Fresh triple QA pending.
- Proposed checkpoint 150: build a bootable test ISO and verify real boot into desktop before publishing as an experimental product; not a final release or promised compatibility milestone.

- 146 verified and promoted at d17bba207f8fcf59217b6f1b83e484fa8ab5cef2; triple QA 49688464167 succeeded (143 unit, 68 Qt, actual xdg-mime switches and native Dolphin/Nemo windows). Native screenshots artifact 16949581564 available; icon rendering not independently rechecked.
- 147 candidate: checkpoint ISO build must extract actual live squashfs, inspect installed dpkg status for all requested packages, compare 11 critical runtime/desktop files byte-for-byte with source and publish live-payload.json. Added parser/negative tests and real mksquashfs/unsquashfs fixture. No checkpoint ISO built or booted here; synthetic fixture is not an installed OS. Fresh triple QA pending.

- 147 verified and promoted at 36cbc354a62357f77c1b3798ad7fa87fb1a64bec; triple QA 49689816302 succeeded, 145 unit and 68 Qt tests, actual SquashFS fixture accepted and stale file rejected. Promotion also triggered interim ISO build 49692320440; this is not checkpoint 150 and its outcome has not yet been verified.
- 148 candidate: QEMU live desktop smoke requires serial graphical readiness followed by a live QMP screenshot, validated binary P6 raster, minimum 640x480, color diversity and SHA256 report. Clear stale readiness outputs, keep user-space boot behavior unchanged. Added negative unit tests and actual synthetic VGA guest QMP fixture (not Rawya desktop). Visual review of the actual checkpoint desktop still required. Fresh triple QA pending.

- 148 verified and promoted at 6cf9f9d7974a3f312ff64ba1ac68569bf1e1456e; triple QA 49692678410 succeeded (146 unit, 68 Qt, actual synthetic QEMU screenshot fixture). ISO 147 build 49692320440 succeeded with live payload verification and artifact 16950359803 (3,223,431,333 bytes ZIP); boot not certified, do not present as final release.
- 149 candidate: checkpoint manifest binds exact source SHA, ISO checksum, byte counts and hashes of payload inspection evidence; verify generated manifest before artifact upload, retain for 30 days subject to repository policy. Unit tests cover checksum corruption, wrong commit and missing/duplicate artifacts. Documentation records Checkpoint 150 and owner installation profile/Cybersecurity Lab Issue #2. Fresh triple QA pending. Changing build workflow can trigger another intermediate build upon promotion; checkpoint 150 remains separate.

- 149 verified and promoted at 92a87961a89749b6d65ae18a17233675c4512baa, triple QA 49739153169 succeeded (148 unit, 68 Qt, actual native file-manager and synthetic QMP fixtures). Intermediate build 49739443734 is separate from checkpoint 150.
- 150 candidate: trigger exact-source ISO build from the checkpoint request on the QA branch. Download the same build artifact in four independent downstream jobs, reverify manifest and source SHA, then require actual QEMU userspace and KDE desktop readiness with screenshot plus BIOS/UEFI firmware captures. Firmware images require visual review and are not automatic boot success. Triple QA, full ISO build and boot evidence must pass before promotion. Issue #2 installation profiles remains next, not implemented in this checkpoint.

- 150 retry1: original triple QA 49739622015 failed two gates because test_iso_provenance hard-coded Checkpoint 108. Replace with bounded checkpoint number parsing, valid/invalid version tests, retain and extend manifest evidence assertions. Original ISO build 49739622059 cannot certify corrected SHA. Retry uses fresh source-specific ISO/boot jobs. Main remains verified 149 until all gates and screenshots reviewed. Do not start 151 before checkpoint acceptance.

- 150 retry1: triple QA 49741219517 and ISO workflow 49741219543 passed automatically; ZIP artifact 16973602304 (3,223,356,455 bytes), exact SHA 3d5ad82dd436ddb395cdd008a2ef95d57f98806a. Manual inspection verified artifact digests and revealed desktop capture was black with cursor despite real Wayland readiness marker; all BIOS/UEFI captures stayed in Debian Live boot menus. Do not promote this candidate or label it a working desktop release. Retry2 strengthens screenshot visibility threshold (>=10% sampled pixels with a channel >=32), waits up to 120 seconds for desktop content, updates synthetic VGA fixture and negative tests; firmware test sends Enter once on default Live entry after initial 30s capture and records through 420s. Screenshot heuristic is not desktop identification; manual review remains mandatory. Build and boot exact corrected SHA again; 151 blocked by 150 acceptance.

- 150 retry2 verified and promoted at 4ecde86c8700ede0ee6fd8375daeea3700f95663: triple QA 49745994411 and all five ISO/boot jobs 49745994431 passed. Verified desktop, BIOS and UEFI artifact ZIP digests; visual review shows actual KDE Welcome Center at 1280x800, BIOS desktop by 300s, UEFI by 420s, and branded splash in both. Earlier black screen is transient in this test environment, not a performance fix. ISO artifact 16975801783 (3,223,304,785 bytes ZIP, expires 2027-01-15), verified in CI, experimental live VM only; no physical hardware or disk install certification.
- 151 candidate: Issue #2 declarative protected-core and eight bilingual optional profiles, strict multi-selection validation, deduplicated requested package set, installed/missing distinction and external requirements, defensive security profile. Added three functional tests and documentation. Existing ISO recipe unchanged; no package installation/removal, no actual installer screen, no package availability/dependency claims. Fresh triple QA pending.

- 151 verified and promoted at 0d78095c7af38cc2e173666a4e85591ce3590f53, triple QA 49772533892 passed (152 unit, 68 Qt).
- 152 candidate: bilingual English/Arabic RTL Qt multi-select profile planner accessible from Settings; required core stays checked, package/requirements preview updates, save and cancel preserve validated choices/language. Added Qt interaction and save-failure tests plus three actual widget screenshot captures. No installer integration or actual package transactions yet. Fresh triple QA and visual review pending.

- 152 retry1: QA 49789067056 source and functional passed (152 unit tests); regression failed one of 70 Qt tests, with mouse clicks at checkbox centers selecting none of three modes. Likely Qt style hit region limited to indicator/text; full profile tile hitButton override fixes intended interaction rather than bypassing click test. Retain original test and add RTL toggle regression. Fresh exact-SHA QA and three real widget captures pending; no screenshots from failed run, no promotion or 153 until corrected UI passes and visual review.

- 152 retry1 verified and promoted at 6cb284b07aef6eee204ff12cefb97c0ba5c5d4e1: all three QA jobs 49825728623 passed; actual English core/mixed and Arabic RTL mixed screenshots from verified artifact 17012308966 (SHA256 6e0379f41a5201c985ef6ede4297181ecc2fd7caf074d28a4341a5897908e09b) visually reviewed. No package operations or installer integration claimed.
- Owner approved revised 800-patch roadmap on 2026-12-18; doc-only commit b2ec00e095cecd88b7563ad47baec7411809eae4 on docs/roadmap-800. Preserve sequential 153–158, reference hardware milestone 200, and candidate VM launcher work. No extra patch count for documentation.
- 153 candidate: read-only installed status from dpkg-query and explicit local APT simulation with --simulate --no-remove against fixed allowlisted desired packages only. Reject malformed/unavailable status, removals, invalid packages, output limits, and timeout. Nonblocking Qt child review, stale result suppression, localized status and negative/real runner fixtures. Five local focused tests passed; local workspace has no dpkg status database, so real dpkg/APT and Qt validation require fresh CI. No package installation, updates, network access, or privilege escalation. Fresh triple QA plus actual package-review screenshot required before promotion.

- 153 verified and promoted at 6e22cd6e15d4e198e6807955c5966ec4c7d2404c: triple QA 50321806970 (157 functional, 72 Qt), actual dpkg and APT dry-run with unchanged status database, native fixtures passed. UI evidence artifact 17237893415 SHA256 408baa8816a61c3b2989b19a80851ca48c66f43e636f1af8265a3040bcb82c27 visually reviewed. Ubuntu runner explicitly blocked mixed plan because firefox-esr had no package candidate; no Rawya package availability conclusion. Roadmap on main. Acceptance issue #2 comment 7844323559.
- 154 candidate: bilingual defensive lab in Settings, explicit read-only six-package installation inventory, local SHA-256 integrity exercise with consent, actual digest/reference match/mismatch, 64 MiB file cap, rejection of symlinks/special files/changed content, asynchronous child and timeout. No network operations, privilege, external tool execution, installation, malware certification or isolated VM. Six focused local tests passed; native Qt/real package status and actual EN/AR captures required via fresh triple QA before promotion.

- 154 verified and promoted at 2376a697171debad8d3acfb2d20b0592266e79b2; triple QA 50324399181 (163 functional, 74 native Qt), all runtime fixtures passed. Actual 760x700 EN match, AR RTL match/mismatch screenshots from artifact 17239218090 SHA256 be02db0071cab28bfe9195a46905e0c3cb844ca3a7dadd38e591176ea7fee1d3 visually verified. No isolated VM, scans/tool execution, package install or malware certification. Acceptance issue #2 comment 7844673000.
- 155 candidate: desired-profile activation/deactivation preview, retained protected and no-longer-requested packages, atomic preference-only transition/revision history (20 records), explicit stage/restore, cancel, stale-window protection, corrupt-state refusal, cooperative lock and preservation of profile metadata in unrelated saves. Seven new focused tests passed locally; fresh exact-SHA triple QA and EN transition/history + AR restoration captures require validation. No package transaction or installation-wide lifecycle certification; no automatic removals, actual file deletion or changes to ISO recipe.
- 156 candidate: local-cache-only download/archive and additional installed-size estimates for missing selected profile packages, with explicit unknown-package accounting and dependency/filesystem limitations. The Settings profile planner exposes a bilingual estimate action; it performs no refresh, network request, download, install or removal. Focused parser/aggregation tests added. Exact-SHA triple QA and actual Qt/VM visual review pending; estimates are partial/informational and not a full dependency closure or installer space guarantee.


- 156: exact-SHA triple QA passed on branch head `3e47719269f7c1d6b74a28c7484f540bae473383`, run `50494691686` (source/syntax, functional/negative, fresh regression/runtime all SUCCESS). This validates CI fixtures and offscreen Qt/runtime checks, not a manual visual review or a real installed guest. Candidate remains unpromoted pending the required visual/VM evidence.
- 157 candidate: added focused tests for selected existing libvirt guest lifecycle, console planning, invalid UUID/URI, missing viewer, wrong-state transitions and libvirt failures. No guest is created, installed, or booted; fresh exact-SHA three-gate review pending.

- 157 candidate: selected local libvirt guest lifecycle safety tests added. Exact SHA `49e8bef8930e288bba13f988d47d612464da7da0`; triple QA run `50497712798` all three jobs SUCCESS. Tests are mocked and do not boot/install a Windows guest.
- 158 candidate: integrated acceptance gate ledger added at `docs/INTEGRATED_CHECKPOINT_158.md`. Preserves 156→157→158 ancestry and records manual VM, UI evidence, cache-estimate and open Issue #6 blockers. Fresh exact-SHA triple QA pending; not promoted.

- 159 candidate: compact centered Dynamic-Island-style Top Bubble with fixed collapsed/expanded widths, bounded screen positioning, and pure geometry regression tests. CI gates pending; manual visual and VM verification still required.

- 160 candidate: newly generated libvirt Windows guest definitions now include one `e1000e` virtual NIC connected to libvirt's `default` NAT network, link up. Focused XML tests verify the interface/model/source and single-NIC invariant. Existing guests are untouched; the patch does not activate or create the host NAT network. Actual DHCP/DNS/internet and Windows driver behavior remain untested pending disposable-VM acceptance. See `docs/VM_GUEST_NETWORKING.md`. Exact-SHA triple QA pending.

- 160 verified on corrected exact SHA `20bd362d2c33f2c64e86933ac84a672a1be6c822`; triple review run `50507132003` all three jobs SUCCESS. Guest NIC XML tests passed; host libvirt NAT activation and real Windows guest DHCP/DNS/internet remain untested.
- 161 verified on exact head `cae40ff95d00a38727678df62a2252cfe18375fc`; triple review run `50572931002` all three jobs SUCCESS (source/syntax, functional/negative, fresh regression/runtime). PR #11 remains draft pending owner-visible KDE/VM acceptance. Arabic locale generation, fonts and keyboard config are present; full KDE RTL, login-screen behavior and physical keyboard switching remain unverified.

- 162 candidate: add read-only inspection of libvirt's predefined `default` network and a separately confirmed start action restricted to local connections and XML explicitly marked NAT with a managed bridge. Existing active networks are not restarted; no autostart, bridge creation, firewall edits or physical LAN exposure. Added negative tests for bridge/routed/remote/missing/failing cases and Windows Bridge controls. Guest DHCP/DNS/internet and live KDE UI remain unverified. Exact-SHA triple QA pending.

- 162 verified on corrected exact head `ff48d647f32a216300b35ff1e52fc932b4adcb40`; triple QA run `50578225650` all three jobs SUCCESS. Review 3 completed offscreen Qt smoke, libvirt/QEMU, package inventory, ISO payload, APK/EXE, and Dolphin/Nemo graphical smoke checks. PR #12 remains Draft/unmerged; real Windows guest DHCP/DNS/internet and owner-visible KDE acceptance are still required.


- 165 candidate: Windows Bridge adds read-only selected-guest DHCP lease inspection through local libvirt `domifaddr --source lease --full`. Validates UUID and local URI, parses IPv4/IPv6 lease rows, handles empty leases and command failures, and adds isolated positive/negative tests. It changes no guest or host network configuration. A DHCP lease does not prove DNS or internet connectivity. Candidate branch `qa/patch-165`, parent exact SHA `604d96f20eca3d8d72cc5fe53a6b63fe32b89775`; triple exact-SHA QA and disposable-VM validation pending.


- 166 candidate: add read-only QEMU guest-agent `guest-network-get-interfaces` inspection for the explicitly selected local VM. Validates UUID/local URI, parses and validates IPv4/IPv6/MAC/prefix fields, rejects malformed responses, and reports guest-agent unavailability without modifying the guest. Windows Bridge gains a dedicated inspection action. Focused tests cover IPv4/IPv6, invalid fields, invalid JSON, missing response, invalid UUID, remote URI, missing virsh and agent failure. Guest-reported addresses do not prove DNS or internet. Branch `qa/patch-166`, parent `915a5663de1f832711499bcaf0ad12136bfcf087`; triple exact-SHA QA pending.


- 167 candidate: correlate read-only guest-agent interface addresses with libvirt DHCP leases by validated MAC and same guest UUID. Reports matching addresses, mismatches, interfaces without leases (possibly static), missing MACs, and unmatched lease MACs. Adds Windows Bridge comparison action and focused tests. Correlation is snapshot-only; no DNS or internet claim. Branch `qa/patch-167`, parent `0119b3b4594b09e7a2ab9a879aa6fffac89ff899`; exact-SHA QA pending.


- 168 candidate: add read-only QEMU guest-agent `guest-info` health/capability inspection. Reports version and enabled supported commands, including whether the guest network-interface query is advertised. Windows Bridge gains a dedicated check; tests cover valid/disabled capability, invalid UUID/remote URI/missing virsh/agent failure/invalid JSON/shape. Does not execute guest commands beyond `guest-info`, install software or change guest state. Branch `qa/patch-168`, parent `3e019f08cef0b9755c24b0140f928c1e57fc21dd`; exact-SHA QA pending.


- 169 candidate: Windows Bridge gains one read-only consolidated guest-network diagnosis combining libvirt NIC XML, DHCP leases, QEMU guest-agent interface addresses and agent capability/version. Correlates DHCP and guest snapshots when available, preserves partial evidence when a source is unavailable, and clearly states that DNS/gateway/TLS/internet are not tested. Added focused injected-fixture tests and docs. Branch `qa/patch-169`, parent `e2de81a07bcbe52bb831c47190bb72c2ab31172f`; exact-SHA triple QA pending. No live Windows VM validation claimed.


- 170 candidate: add explicit atomic UTF-8 JSON export of the latest consolidated Windows guest network diagnosis. Export cache is invalidated on guest/connection selection changes; UI warns that UUID, MAC and private IP details may be present. Added strict stable JSON serialization tests and privacy/export documentation. Branch `qa/patch-170`, parent `46d9ff29fb05b580df071c54c6d347dce01f8d9b`; exact-SHA triple QA pending. No live VM/UI validation claimed.


- 170 verified on exact SHA `e9ad0a351c22aef3a6ce2e4569c4fdb09f0c44fd`; triple review run `50600645422` passed all three jobs (source/syntax, functional/negative, fresh regression/runtime). CI included offscreen Qt smoke, package inventory, QEMU/libvirt checks, and native Dolphin/Nemo graphical smoke. This is CI evidence, not manual physical-device or live Windows guest acceptance.
- 171 candidate: add a separate explicit privacy-redacted JSON export. Redacts UUID/MAC values, generalizes IPv4 to /24 and IPv6 to /64, masks malformed address fields, preserves other report context and does not mutate the original cached evidence. Adds nested IPv4/IPv6/UUID/MAC and malformed-field tests plus export documentation. Full export remains available. Branch `qa/patch-171`, parent exact SHA `e9ad0a351c22aef3a6ce2e4569c4fdb09f0c44fd`; exact-SHA triple QA pending. Redaction is not a guarantee for arbitrary free-text error messages; inspect before sharing.


- 172 candidate: add a strictly offline saved network-report viewer. Import is bounded to 2 MiB, strict UTF-8, rejects duplicate JSON keys and non-finite numbers, validates the report envelope, and displays only summary metadata without associating the file with a live VM or invoking libvirt. Added parser negative/positive tests and documentation. Branch `qa/patch-172`, parent exact SHA `12afb94a14c1775ea952cf47b9868f6e41d5ec4c`; exact-SHA triple QA pending. No live Windows VM or manual Qt UI validation claimed.


- 173 candidate: add offline comparison of two saved guest-network JSON reports. Compares state, source/error categories and available DHCP/guest-agent correlation counts without exposing raw address values. Identity is considered same only for matching valid UUIDs; redacted/missing UUIDs remain unknown. Imported summary is displayed as plain text. Added comparison positive/negative tests and documentation. Branch `qa/patch-173`, parent exact SHA `6220311b8e55026fe429d2374d1737c05275a992`; exact-SHA triple QA pending. No live VM or manual UI validation claimed.


- 174 candidate: add explicit atomic export of the last successful offline comparison between two saved network reports. The versioned UTF-8 JSON summary is allowlisted to identity confidence, before/after states, source/error category changes, non-negative correlation counts, and the offline evidence boundary; it excludes UUID, MAC, IP, source payloads and free-text source errors. Export is unavailable until a comparison succeeds. Added strict serializer positive/negative tests and documentation. Branch qa/patch-174, parent exact SHA 6d1864cd4e9d0e4e7b06c70fa4e3dfdb79ddc11b; fresh exact-SHA triple QA pending. No live VM or manual Windows UI acceptance claimed.


- 175 candidate: add an offline viewer for exported network-comparison summaries. The parser enforces a 2 MiB UTF-8 limit, unique JSON keys, finite numbers, exact versioned schema/field allowlist, bounded category arrays and non-negative integer counts. Windows Bridge displays only validated metadata as plain text and never reloads source reports or contacts a guest. Added parser round-trip and negative tests plus Qt smoke coverage and docs. Branch qa/patch-175, parent exact SHA 831fafbb0a3e44995dd5ea9dc7468dffbce16423; exact-head triple QA passed on 095c5db786f86318b0d96e0a6bc434aa81749539 after correcting the non-finite test fixture. No live VM or manual Windows guest validation claimed.


- 176 candidate: harden the offline comparison-summary parser against unencodable Python strings and lone Unicode surrogates, and require positive integer byte limits (reject bool/float/string values). Added regression tests for raw unpaired surrogates, JSON-escaped surrogate values and invalid parser limits, plus documentation. Branch qa/patch-176, parent exact SHA 095c5db786f86318b0d96e0a6bc434aa81749539; exact-head triple QA pending. No live VM or manual Qt UI acceptance claimed.


- 177 candidate: harden offline comparison of imported report metadata before set operations and sorting. Validate bounded UTF-8 source/error labels, bounded report states and map sizes, and correlation count keys/values; reject mixed key types, lone surrogates, negative values and booleans. Added positive-path-preserving negative tests and documentation. Branch qa/patch-177, parent exact Patch 176 SHA e3dff08f4c4dcbf6a1a19a72021714f55f59fa60; fresh exact-SHA triple QA pending. No live VM or manual Qt UI acceptance claimed.


- 178 candidate: align offline comparison-summary serialization with the strict importer's schema limits. The exporter now validates bounded UTF-8 state/boundary/category text, list/count cardinality, duplicate category labels, and non-negative integer counters before writing; malformed surrogates and oversized values are rejected. Added negative boundary tests and serializer-to-parser compatibility coverage. Branch qa/patch-178, parent exact Patch 177 SHA 3d35262b11eff0662ef1cba039ff2bc536067901; fresh exact-head triple QA pending. No live VM/manual Qt UI acceptance claimed.

- 178 retry1: exact-head QA run `50841857806` exposed a test-contract mismatch: boolean correlation counts were correctly rejected, but the exporter error omitted the documented non-negative-integer wording asserted by the negative test. Correct the validation message to state the actual accepted type; rerun all three gates on the new exact SHA. No feature behavior or VM/network operation changes.

- 178 retry2: the first repair surfaced a second assertion-contract mismatch for malformed Unicode count keys. Preserve both useful diagnostics in one stable message (`invalid counts`, bounded UTF-8 keys, non-negative integer values); the validation behavior itself was already correctly rejecting the input. Fresh exact-head triple QA required.


- 179 candidate: add a bounded, local privacy-audit helper for diagnostic reports before sharing. It scans nested string fields and keys for UUID/MAC/IPv4/IPv6 patterns, returns only opaque locations and identifier types (never matched values), caps findings at 256 and explicitly marks traversal truncation. Adds positive, negative, no-value-leak and traversal-limit tests plus documentation. Branch qa/patch-179, parent exact Patch 178 SHA 1cbf4b432580552678a6d3a7d644a963232f1ec4. Heuristic only; no guarantee of complete privacy, no UI integration, no VM/network calls. Fresh exact-SHA triple QA required.


- 180 candidate: integrate the Patch 179 local identifier audit into Windows Bridge. Adds a visible action for the last in-memory read-only network diagnostic; reports only potential identifier count/types, hides matched values, warns about heuristic limits and manual review, and clears audit state when guest/connection selection changes. Adds Qt smoke coverage for missing report, UUID/MAC/IPv4/IPv6 detection, UI no-value-leak and reset. Branch qa/patch-180, parent exact Patch 179 SHA 16f0a2bb612661687fd60dd925af8365f847ac5c. No automatic blocking/redaction, file write, guest operation or network call. Fresh exact-SHA triple QA required.


- 181 candidate: add a bounded read-only installer storage preflight. A fixed `lsblk --json --bytes` command (no shell, five-second timeout) feeds a strict parser with byte/node/depth limits and duplicate-key rejection. Disk summaries omit serial numbers and flag any disk with mounted descendants or read-only state as protected; removable unmounted writable disks remain advisory manual-selection candidates. Adds positive/negative synthetic inventory tests and explicit no-write documentation. Branch `qa/patch-181`, parent exact Patch 180 SHA `2e5d35ba401c5dd0d42484d85146d2942d5ad975`. No partitioning, formatting, mount operation, physical-disk test, or installer certification. Fresh exact-SHA triple QA required.


- 182 candidate: expose the Patch 181 storage inventory through Settings as a read-only dialog. The table shows device path, capacity, model/transport, mountpoints and protected/advisory assessment; it is non-editable, has no target-selection action, and supports an explicit rescan. On inventory errors it clears the table and reports unavailable rather than retaining stale rows. Adds syntax/static UI coverage and docs. Branch `qa/patch-182`, parent exact Patch 181 SHA `b943485ff5d7460cfc817eb4d0b1cfe793a3c7c2`. No partitioning, formatting, mount operations, package installation, or physical-device validation. Fresh exact-SHA triple QA required.


- 182 verified on exact head `6c5c40fec20b44550f0df108729a539be1d5ceca`; triple review run `51069050290` passed all three jobs, including offscreen Qt smoke and native runtime fixtures. The missing Settings handler was fixed and covered by a Qt click regression. PR #32 remains Draft/unmerged; no physical-disk or installer acceptance is claimed.
- 183 candidate: add configurable required-capacity and reserve thresholds to the read-only storage preflight. Estimates compare only raw `lsblk` device capacity; they do not measure filesystem free space or approve a target. Protected/ineligible devices remain excluded from a positive estimate. Added parser arithmetic boundary tests, Qt recalculation smoke and explicit scope documentation. Branch `qa/patch-183`, parent exact Patch 182 SHA `6c5c40fec20b44550f0df108729a539be1d5ceca`; fresh exact-SHA triple QA pending. No disk writes, partitioning, formatting, mount operations or physical-device validation.


- 183 verified on exact head `9e3340787138c9f48446ccfc7eb49f69f4981d89`; triple review run `51297121877` passed all three jobs. Review 3 completed package inventory, Qt smoke, Java, EXE, APK signature, libvirt/QEMU, VM disk, desktop capture, native Dolphin/Nemo graphical smoke, and artifact upload. PR #33 remains Draft/unmerged. This is CI evidence only; no physical-device install or disk-write validation.
- 184 candidate: compare successive successful read-only storage snapshots using only path, raw capacity, model, transport and removable flag. Reports added/removed paths, changes to available identity fields, and safety-state changes separately; never collects serial numbers or unique hardware identifiers. Settings shows a compact delta summary after refresh. Added positive/negative parser tests. Matching attributes are not proof of stable physical identity; no target selection, partitioning, formatting, mounting or disk writes. Branch `qa/patch-184`, parent exact Patch 183 SHA `9e3340787138c9f48446ccfc7eb49f69f4981d89`; fresh exact-head triple QA pending.


- 184 verified on exact head `76e449432d110c95b31d14469aab4b699ef98c89`; triple review run `51399779794` passed all three jobs. Review 3 completed package inventory, Qt smoke, Java, EXE, APK signature, libvirt/QEMU, VM disk, desktop capture, native Dolphin/Nemo graphical smoke, and artifact uploads. PR #34 remains Draft/unmerged. CI evidence only; no physical disk or installation validation.
- 185 candidate: storage preflight now permits highlighting one row to inspect a candidate's existing read-only facts in a dedicated preview panel. The panel explicitly says PREVIEW ONLY; it is not an installation target and is not saved. Preview clears on rescan and inventory errors. No target property, commit/confirm action, partitioning, formatting, mounting or disk writes. Qt smoke coverage asserts row preview, warning text and reset behavior. Branch `qa/patch-185`, parent exact Patch 184 SHA `76e449432d110c95b31d14469aab4b699ef98c89`; exact-head triple QA pending.

## Patch 186 candidate — Arabic interface for the Top Bubble and Controls (qa/patch-186)

Child of the Patch 156–185 integrated stack. Adds `localization.py` (English/Egyptian
Arabic string table, RTL helper, persisted `interface_language` preference), wires the
Top Bubble and the Controls window to it, and flips layout direction to right-to-left
with Arabic weekday names in the clock. 13 new tests in `tests/test_localization.py`
including offscreen Qt assertions on the real Bubble. See `docs/ARABIC_UI.md`.

Limits: third-party applications, the KDE desktop and the installer are not localized,
and no live-ISO or physical-keyboard behaviour is claimed. Candidate only — no merge,
no promotion, and the 156–185 stack keeps its order.

- 187 candidate: first recovery building block, read-only and bounded. `recovery_snapshots.py` parses one `manifest.json` (safe ids, whole-number timestamps and sizes, 256 KB / 256 entry caps, duplicate keys and ids rejected) and reports each snapshot's age in days, size, whether its directory is really present, and a future-timestamp flag, newest first. A missing root, a symlinked root or manifest, and a broken manifest all report `unavailable` with a reason rather than an empty list. Symbolic links are never followed; a test asserts the directory's names and mtimes are unchanged after a read. No restore, delete, mount, rename or write of any kind, and no snapshot selection. 17 tests in `tests/test_recovery_snapshots.py`. See `docs/RECOVERY_SNAPSHOTS.md`. Branch `qa/patch-187`, parent exact head `0244b2c`; exact-head triple QA pending.

- 188 candidate: installer profile document. The chosen optional profiles now have one saved, versioned shape (`schema_version` 1) with a trimmed name, `en`/`ar` language, the canonical profile selection and a creation timestamp. `build_document`, `validate_document`, `to_json`, `parse_document`, `resolve` and `describe` in `installer_profile_document.py`; resolution returns exactly the planner's package plan plus the document's name and language, core always included and external licences still visible as text. 64 KB cap, duplicate JSON keys rejected, unknown schema versions and unknown profile keys rejected, names trimmed never truncated. No file write, no package command, no network call. 17 tests in `tests/test_installer_profile_document.py`. See `docs/INSTALLER_PROFILES.md`. Branch `qa/patch-188`, parent `1271970` (Patch 187); exact-head triple QA pending.

- 189 candidate: driver inventory, read-only. `driver_inventory.py` parses bounded `lspci -nnk` text into PCI records (slot, class name, vendor/device ids, bound driver, alternative modules), then summarises by class and lists every device with no bound driver, sorted by slot. 512 KB / 512 device caps, UTF-8 required, malformed records skipped and input that is not text rejected. It never loads, unloads, installs or removes a driver and never changes a module parameter. A missing driver is not treated as proof of unsupported hardware. 10 tests in `tests/test_driver_inventory.py`. See `docs/DRIVER_INVENTORY.md`. Branch `qa/patch-189`, parent `e35d809` (Patch 188); exact-head triple QA pending.

- 190 candidate: installation readiness verdict. `install_readiness.py` joins the profile document (188), the recovery snapshot inventory (187) and the PCI/driver inventory (189) into one read-only answer: `blocked` when storage facts are unavailable or the profile resolves to no packages, `attention` when devices have no bound driver, external requirements exist or no recovery snapshot is recorded, otherwise `ready`. Blockers and warnings stay separate, and bad inputs are rejected instead of being flattened into "ready". It performs no I/O and installs nothing. 7 tests in `tests/test_install_readiness.py`. See `docs/INSTALL_READINESS.md`. Branch `qa/patch-190`, parent `bd24e94` (Patch 189); exact-head triple QA pending.

- 191 candidate: persist the installer profile. `installer_profile_store.py` writes one `installer-profile.json` inside a caller-named root using a temporary file, fsync and `os.replace`, so a reader never sees a half-written document and an existing one is replaced only when the new one is complete. It refuses a missing or symlinked root, a symlinked existing document, a path that escapes the root, an invalid document before any write, and documents over 64 KB. `load_document` raises FileNotFoundError for "nothing saved yet" so that stays distinct from "saved but unreadable". No disk device is touched and nothing is installed. 9 tests in `tests/test_installer_profile_store.py`. See `docs/INSTALLER_PROFILE_STORE.md`. Branch `qa/patch-191`, parent `e64a98b` (Patch 190); exact-head triple QA pending.
- 192 candidate: the audit trail. `audit_log.py` appends one JSON line for every action that changes a user's files or consent, and each line carries the SHA-256 of the line before it, so an edit, a reorder or an inserted line is reported at its exact position instead of passing as history. A missing or unreadable trail is `unknown`, never `ok`, and a damaged line stops a read instead of being skipped. Recording never raises at the user's screen: a full disk or a read-only home returns `False`. The file is capped at 512 KiB, rotates once, and the rotated trail keeps the chain. Stated limits: a removed tail is not detectable without an external anchor, and this is not a system-wide security log. First patch of the roadmap's vision-and-identity phase. 12 tests in `tests/test_audit_log.py`. See `docs/AUDIT_LOG.md`. Branch `qa/patch-192`, parent `4c498a1` (main after the roadmap docs); exact-head triple QA pending.

- 193 candidate: the trash records itself. `trash.MascotTrash.move` and `restore` now write one audit entry each (original path and trash token) through `audit_log`, so the reversible quarantine leaves a checkable trail. A refused restore records nothing extra, and an unwritable audit location still lets the move and the restore happen: the trash never depends on the log. Consent screens, the defensive lab and the installer stay unwired on purpose. 3 new tests in `tests/test_trash.py` (5/5 with the existing ones). See `docs/AUDIT_LOG.md`. Branch `qa/patch-193`, parent `main` after P192; exact-head triple QA pending.
## Patch 186 candidate — desktop session, companion and privacy gate (branch head 3607364)
- 194 candidate: four honest program states. `program_status.py` answers the owner's transparency rule — installed, available, not installed, unknown — from dpkg and the local APT metadata only: no refresh, download, install, removal, sudo or network. A package counts as installed only at dpkg status `installed`; a package that is not installed is `available` when the local metadata carries a candidate and `not-installed` when it reports `(none)`; anything the machine cannot answer is `unknown` with its reason kept beside it, and an unreadable package database makes every program unknown instead of looking complete. Only reviewed names are accepted; an unknown name, a duplicate or a non-list is rejected. 9 tests in `tests/test_program_status.py`. See `docs/PROGRAM_STATUS.md`. No interface is wired yet. Branch `qa/patch-194`, parent `9de242f` (main after P193); exact-head triple QA pending.

- 195 candidate: partition layout and a dual-boot preview that cannot execute. `partition_plan.py` reads one bounded, read-only lsblk snapshot at partition level (path, size, filesystem, mountpoints) and reports allocated and unallocated space per disk, LUKS/LVM containers, whether an EFI partition is visible, and whether anything is mounted. `plan_dual_boot` previews what an install would need and always returns `executes: false`: blocked for a removable, read-only or mounted target, for a UEFI install with no EFI partition, or for insufficient unallocated space; `unknown` when a container hides the space or the sizes disagree; `ok-to-plan` only when every fact is measured. Nothing is partitioned, formatted, mounted or written, and no UUID or serial is collected. 14 tests in `tests/test_partition_plan.py`. See `docs/PARTITION_PLAN.md`. Branch `qa/patch-195`, parent `51db655` (main after P194); exact-head triple QA pending.
The branch moved well past the Arabic interface. This section records what is on the
- 196 candidate: a file restore that verifies before it writes. `file_restore.py` plans a restore from a snapshot directory with its own `files.json` manifest (relative paths only, bounded count and size, no repeated paths), hashes every source and writes nothing while planning. `apply_restore` runs only with the plan's own digest as an explicit confirmation, refuses a plan edited afterwards, re-verifies every source in a pass before the target root is even created and again per file, writes atomically (temp file, fsync, `os.replace`), stays inside the caller-named root and refuses symlinked destinations. It never deletes anything, leaves unrelated files alone and is idempotent. It is not a system restore and does not touch a block device. 15 tests in `tests/test_file_restore.py`. See `docs/FILE_RESTORE.md`. Branch `qa/patch-196`, parent `df0a027` (main after P195); exact-head triple QA pending.
head now and what has actually been run, so the next person does not have to read the
- 197 candidate: pre-install power and firmware check. `install_environment.py` reads `/sys/class/power_supply` and `/sys/firmware/efi` only and returns one verdict: `blocked` on a battery below 40%, `attention` for running on battery at all, a machine that reports no power information, an enabled Secure Boot or an unreadable firmware mode, `ready` otherwise. A battery that is absent, unreadable or out of range is skipped rather than guessed, and a missing efivars entry leaves Secure Boot `null` instead of assumed off. It installs, mounts and writes nothing. 17 tests in `tests/test_install_environment.py`. See `docs/INSTALL_ENVIRONMENT.md`. Branch `qa/patch-197`, parent `6bfa963` (main after P196); exact-head triple QA pending.
commit log to find out.
- 198 candidate: restore from a recorded snapshot. `snapshot_restore.py` joins the recovery inventory to the verified file restore: the snapshot must be recorded, its directory present and not a symlink, and the size the inventory recorded must equal the total its own `files.json` describes — two records that disagree are `blocked` with both numbers, never a partial restore. The plan is `file_restore`'s own, so the confirmation digest and the per-file hashing still apply. 11 tests in `tests/test_snapshot_restore.py`. See `docs/SNAPSHOT_RESTORE.md`. Branch `qa/patch-198`, parent `14acca6`; merged as PR #56 at `560b6b9` after triple QA passed.
- 199 candidate: verify an interrupted restore. `restore_verify.py` compares the target directory with the snapshot manifest and reports `complete`, `missing` or `mismatched` per file with both hashes, a whole-restore state of `complete`/`partial`/`empty`/`blocked`, and the `pending` paths for a retry. A symlink in the target is `mismatched` and is never opened, and extra files are not treated as problems. It writes and deletes nothing. 10 tests in `tests/test_restore_verify.py`. See `docs/RESTORE_VERIFY.md`. Branch `qa/patch-199`, parent `560b6b9`; merged as PR #57 at `c3ca8a0` after triple QA passed.
- 200 candidate: the documentation the restore patches owed. `docs/SNAPSHOT_RESTORE.md` and `docs/RESTORE_VERIFY.md` record what patches 198 and 199 do and, as importantly, what they do not: no system restore, no block-device access, no interface yet, and a hash match that proves bytes rather than safety. Their PROGRESS entries are added here too, so the ledger matches main. Docs only: no code and no behaviour change.
- 201 candidate: the phase-2 checkpoint ledger. `docs/INTEGRATED_CHECKPOINT_201.md` records patches 192–200 with their PR, exact reviewed head, triple-review run and merge commit, then separates what the checkpoint proves (new unit coverage and read-only guarantees) from what it does not: no image was rebuilt after these patches, so the published v1.1 ISO does not contain them; no real hardware, disk, dual-boot write or battery behaviour was observed; and no interface is wired to the new modules. Blocked items and the evidence the next checkpoint must show are listed plainly. Docs only.

### Verified image

- Build 52047812622 on `3607364`, all six jobs green: build, privacy gate,
  live-boot (userspace), live-boot (desktop), firmware (bios), firmware (uefi).
- `live-image-amd64.hybrid.iso`, 3,251,601,408 bytes, sha256
  `fa5b1a41459029a568a0f8bd32ebd2a65c90d86dddd99e302fe052c1e16a6e92`.
- The desktop capture is a real QEMU session: wallpaper, the companion and the island
  are on screen, and the window list taken inside the guest shows exactly two of our
  windows (island 416x148, companion 96x96).
- Acceptance is still what it was: this is an automated live-boot check, not a
  physical-machine or owner-device acceptance, and not a boot certification.

### What was fixed on the way

- The glass-panel hook quit `plasmashell` to apply the panel opacity. The shell did not
  come back, so the session had no wallpaper and no panel and the desktop capture was
  black for 420 seconds. The value is written for the next session now and nothing is
  restarted.
- The companion ran as a native Wayland client and painted as an opaque black square:
  the guest journal shows `kmsro: driver missing` and `failed to create dri2 screen`, so
  Qt fell back to software EGL, where the surface has no alpha. The autostart runs the
  companion through XWayland now, which keeps the alpha.
- The clock label was built without a parent, so the first `setVisible(True)` turned it
  into a window of its own in the middle of the desktop. It is parented and stays
  hidden; the current design has no clock on the pill.
- The island asked for a KWin blur through `xprop` on every session, and `xprop`
  segfaults against the XWayland id it was handed. The call runs only on X11.

### What was added

- Privacy gate step that fails closed, with a residue hook for build leftovers.
- Island: one element, owner's shape, content sizing that grows instead of clipping,
  progress ring, task rows, window adoption, companion detach, and the companion drawn
  with body lighting and a floor shadow inside the lens.
- Arabic is complete: the three readings and the language button name the language they
  are in, and the button carries a globe icon.
- Tests: 513 unit tests plus the Qt smoke suite; the only local failures are
  `hashlib.file_digest` on the local Python 3.10, which CI does not hit on 3.12.
- `tests/test_island_zoom.py` holds the owner's acceptance test — Arabic at 200% with
  nothing clipped — in the suite.
- `rawya-window-dump` runs beside the GUI probe under the same opt-in kernel flag and
  prints the session's windows to the console, which is what identified the black
  square. It never runs on a normal boot and reads no user data.

### Limits

- Candidate only: no merge, no promotion, no release. The 156-185 stack keeps its order.
- The privacy gate proves the built image carries no host or personal paths; it is not a
  security audit of the packages.
- The window dump is a diagnostic, not a test assertion.

## Patch 204-205 — Security Center (report and window)

The Security Center is now one read-only report with a reason on every line, and
one window that shows it.

- `usr/lib/abo-rawya/security_center.py` collects four facts: the privilege state
  of the service units, the age of the ClamAV rule files, the firewall state from
  `/etc/ufw/ufw.conf`, and the time of the last successful update. Each section
  returns `ok`, `attention` or `unknown` with its reasons; a missing input is
  `unknown`, never `ok`.
- `usr/lib/abo-rawya/security_center_ui.py` is the window: four sections with
  their states and reasons, English and Arabic with right-to-left for Arabic, and
  two buttons, "Check again" and "Close".
- Nothing here calls systemd, changes a firewall rule, downloads signatures or
  writes to the disk. Tests check the source for command execution and write
  calls.
- `ufw_conf_to_status_text` translates ufw's `DROP`/`ACCEPT` into `deny`/`allow`;
  without it the firewall section reported an open firewall that was closed.
- Tests: 28 in `tests/test_security_center.py` and 19 in
  `tests/test_security_center_ui.py`, including a guard that runs the unit audit
  over the units that actually ship.
- Details: `docs/SECURITY_CENTER.md`.

## Patch 207-209 — guest safety guards

Three read-only decisions around the Windows guest, one for each rule the owner
set for it.

- `vm_network_policy.py` reads a libvirt network definition and a domain
  definition and says whether the guest opens anything to the outside: a forward
  mode other than NAT, a host interface binding, a forwarded port, a bridged
  interface or a passed-through device all raise attention, with the reason.
- `vm_shutdown_plan.py` decides the next step in closing a guest: ask it, wait
  out the 180 second grace period, then ask the owner. Consent never skips the
  wait, and nothing is forced without it.
- `vm_snapshot_budget.py` refuses a snapshot that does not fit: growth estimate
  plus a 20 GiB reserve against the free space, and a limit of four snapshots per
  guest.
- None of them calls libvirt, `virsh` or `qemu-img`; none reads or writes a disk.
- Tests: 23, 21 and 16.
- Details: `docs/VM_GUEST_SAFETY.md`.

## Patch 211-212 — guest diagnostics

Two judges that read a record instead of touching the machine.

- `vm_tls_probe.py` judges a TLS handshake recorded inside the guest: obsolete
  protocol, name mismatch, an expired or soon-to-expire certificate and a failed
  handshake each raise attention with the reason, and a record that cannot answer
  is unknown, never ok. `judge_probes` covers gateway, name lookup and TLS
  together, and `report_lines` writes the result without addresses.
- `vm_resource_fit.py` judges the guest's share from what it actually used: 90%
  or more needs more memory, 40% or less could give some back, more than 5% steal
  means the host is oversubscribed. A change is refused when it would leave the
  host under 4 GiB or without a CPU of its own.
- Neither opens a connection, allocates memory or edits a domain.
- Tests: 23 and 22.
- Details: `docs/VM_GUEST_DIAGNOSTICS.md`.

## Patch 214-217 — runtime safety guards

Four decisions around running a program, all read-only.

- `runtime_inspector.py` shows kind, size, digest, architecture and signature
  state, then proposes a route with its reason: signed Windows programs go to
  Wine, unsigned ones to the VM first, AppImages and Linux programs run natively,
  packages go to the package manager, and an unidentified file is inspected
  first. Every route carries `needs_confirmation`.
- `launch_guard.py` compares the checked record with the facts read just before
  launch and refuses on a size, time or digest change, a missing or unreadable
  file, a record without a digest, or no approval.
- `run_ledger.py` records every run (bounded at 100 per application, 500 total)
  and plans the revocation: forget the runs, and delete the named prefix when the
  owner asks, while refusing to act on a running application.
- `wine_prefix_backup.py` allows a copy only when it fits beside a 2 GiB reserve
  and under three kept copies, and refuses a restore onto a prefix in use, from an
  incomplete copy, or over an existing prefix without agreement.
- Tests: 20, 21, 21 and 19.
- Details: `docs/RUNTIME_SAFETY.md`.

## Patch 219-221 — desktop direction, dock and settings

- `rtl_apply.py` sets right-to-left on a widget tree for Arabic, Hebrew, Farsi and
  Urdu, and keeps paths, links, digests, versions and bare numbers left to right
  inside that text. The tests skip themselves where PyQt6 is absent.
- `dock_model.py` arranges the dock: pin, unpin, move and running indicators, with
  a limit of 12, no duplicates, installed applications only, and a refused change
  returning the list untouched with its reason.
- `settings_history.py` checks each value against its range, keeps the previous
  value in a bounded history, undoes one step at a time, resets to the defaults,
  and returns the ordered steps of a save that cannot leave half a file behind.
- Tests: 22, 25 and 24.
- Details: `docs/DESKTOP_DIRECTION_AND_SETTINGS.md`.

## Patch 223-227 — مكان سطح المكتب، الاختصارات، الحجم واللغة

- `desktop_placement.py` places the dock on one of the four screen edges, keeps it
  on a screen that exists, and refuses a placement that would leave the owner with
  no dock at all. It also says which edge a second screen should use so the two do
  not face each other.
- `shortcut_map.py` is the table of the five places the owner works in (Workspace,
  Mascot Studio, Runtime, Design, Files): one key opens one place, a key already in
  use is refused before it is saved, and a saved table with two places on one key
  is reported instead of half applied.
- `shortcut_install.py` turns that table into the files the desktop reads: one
  launcher entry per place plus the shortcut file that points each key at its
  launcher. A table with a shared key, or a place with no command behind it,
  produces no files at all.
- `display_scale.py` carries the three sizes the owner asked for (100, 150 and 200
  percent), suggests one from the screen's pixels, gives the text and icon size at
  each, says whether a change needs a restart, and keeps the choice in the settings
  the caller saves.
- `language_choice.py` keeps the language the owner picked instead of asking again:
  Arabic and English, a tag like `ar-EG` read as `ar`, Arabic opening the interface
  right to left, and a refusal when the language is already the one in use.
- Tests: 19, 19, 27, 34 and 39.
- Details: `docs/DESKTOP_PERSONALISATION.md`.
- Still open in this phase: the widgets (clock, weather, calendar, tasks, notes),
  Design Studio, the hundred templates, theme import and export with rollback, and
  the translation of the project interface.

## Patch 229-233 — الودجات، الثيم، القوالب، كلام الواجهة وDesign Studio

- `widget_board.py` keeps the five widgets the owner asked for (clock, weather,
  calendar, tasks, notes): on and off, the order they sit in, three sizes, a
  refusal for a widget that is already there, and a list of what each widget still
  needs before it can show anything (a place for the weather, an account for the
  calendar and the tasks).
- `theme_bundle.py` takes a theme out as one text and brings it back: every colour
  role checked before anything is applied, a theme from another version refused,
  and the last five themes kept so one step back is always possible.
- `template_catalog.py` is the hundred templates, twenty in each of five groups,
  each with a name in Arabic and in English, its starting blocks and its page
  count, found by id or by searching either name.
- `project_ui_text.py` holds the words of the project screen in both languages,
  falls back to the other language when a word is missing there, and refuses a key
  nobody wrote instead of showing the key on screen.
- `design_studio.py` is the page under the studio: an ordered list of layers with a
  kind, a place and a size, added, removed, moved, resized, brought forward or sent
  back, with a layer that would fall off the page refused and a click landing on
  the frontmost layer under it.
- Tests: 41, 36, 30, 27 and 44.
- Details: `docs/DESKTOP_WORKSPACE_AND_TEMPLATES.md`.
- This closes the desktop phase: dock, placement, shortcuts, screen size, language,
  widgets, theme travel, templates, the project words and the design page.

## Patch 235-239 — الرفيق الذكي: الحركات، الملفات، اللعب، المشغل والاستوديو

- `mascot_motion.py` is the seven motions the owner asked for (sleep, wake, eat,
  curiosity, approach, hide, chase): how long each runs, whether it can be cut
  short, what it needs first (food to eat, a target to chase), and a refusal for a
  second motion on top of one that cannot be cut short.
- `drop_consent.py` makes a dropped file ask first: a preview never opens contents,
  reading and deleting each need their own yes for that exact file, an answer goes
  stale after five minutes, and a delete always lands in the bin with a thirty-day
  way back.
- `pause_rules.py` keeps the mascot still: during a game it may only sleep or hide,
  it may not look at the screen and may not notify; in incognito it may only sleep
  and sees nothing at all.
- `media_sidecar.py` puts a player beside the companion: three panel sizes, the
  largest that fits is chosen, the panel sits on the right with a margin, a size
  that does not fit is refused, music makes the mascot dance and video makes it
  curious.
- `developer_workspace.py` separates the tools that are installed from the ones
  that are only available, names a required tool that is missing, and lets a build
  or a test run only when the tool is installed, the project is trusted and the
  owner asked for that run. Opening a project never runs anything.
- Tests: 35, 31, 31, 34 and 31.
- Details: `docs/MASCOT_COMPANION.md`.
- Still open in this phase: the reading and eating motions that must not capture
  content.

## Patch 241 — الرفيق يقرأ ويأكل للمشهد فقط

- `motion_without_capture.py` turns a file into the only two facts the mascot may
  hold: what kind it is (judged by its ending) and how big in one of four coarse
  buckets. It picks the motion that goes with the kind, says plainly that nothing
  was opened, and keeps no name.
- Reading the contents at all is a separate answer that needs a consent, and without
  one the answer is a refusal rather than a silent read.
- Tests: 36.
- Details: `docs/MASCOT_COMPANION.md`.
- This closes the mascot phase: motions, dropped files, pause during games and
  incognito, the player beside it, the developer studio, and the capture-free show.

## Patch 243-246 — محرك Abbshdy AI على Cloudflare

- `model_registry.py` is the catalogue of models as data: family, parameter count,
  quantisation, memory and graphics memory, where it comes from and its licence. A
  model with no licence, or one nobody can name, is refused, and graphics memory
  above memory is refused too. It answers what fits smallest first. Nothing is
  downloaded and no model is chosen.
- `privacy_panel.py` counts only what would really leave the machine: local work
  always stays, a service that is not allowed keeps its pieces here, and the total is
  split per service and shown in KB, MB or GB.
- `engine_budget.py` keeps the machine free: a share of memory (70% by default, 10-95
  allowed) less a 1 GB reserve; a model over the budget is refused; a game leaves a
  zero budget and stops the engine; what was held is handed back.
- `cloud_engine.py` is the engine itself, on Cloudflare Workers AI's free allocation,
  which is the owner's decision of 29 December 2026: the model ids, the licences they
  ship under (Granite 4.0 Apache-2.0, Llama 3.2 Community Licence, Qwen3 Apache-2.0)
  and Cloudflare's Neuron prices per million tokens, each with its source; the 10,000
  Neurons a day allowance, reset at 00:00 UTC, as a stop before the call rather than
  an error after it; the models Cloudflare wants a billing method for refused
  outright; the request body and the URL the REST API expects; and a reading of the
  reply that keeps Cloudflare's own reason.
- Tests: 31, 37, 28 and 51.
- Details: `docs/AI_ENGINE.md`.
- What it does not do: `cloud_engine.py` sends nothing and holds no credential. The
  engine answers no question until the owner's Cloudflare account id and an API token
  are put in place on the machine. No model is downloaded, no licence is
  bought, and nothing is spent.

## Patch 249-250 — ذاكرة المحرك والهارنس

- `engine_memory.py` is the engine's own memory on the machine. Every item carries
  whether it is private, and only the rest may leave: a question sent to a service
  carries only what the owner allowed. Wiping sticks — one item, one kind, or
  everything — and `wipe_file()` empties the file behind the store too, so nothing
  comes back. The store is a JSON file at 0600 and it never touches another file.
- `engine_benchmark.py` is the harness for the owner's hundred tasks. A task is a
  prompt plus checks (a phrase that must be there, one that must not, a longest
  length, whether the answer is Arabic). It scores each answer, and when the engine
  stops it marks the rest as not run with the reason kept, never as a failure.
  `summary()` gives passed, failed, not run, the pass rate over what actually ran,
  and the Neurons the run cost.
- Tests: 28 and 36.
- Details: `docs/AI_ENGINE.md`.
- What it does not do: the harness holds twenty worked tasks, not the hundred, and
  says so; the rest are the owner's own. No task has been run against a real engine,
  because there is still no account and no token.

## Patch 251-253 — المحادثة والـ١٠٠ مهمة

- `engine_chat.py` is the conversation with the engine: turns in order with a
  system line, trimmed from the oldest end until the send fits the character and
  turn limits, and never the newest question that goes. When the engine stops, the
  question stays and no answer is invented for it.
- `benchmark_tasks.py` is the hundred tasks, written as data in ten groups of ten:
  the owner's own project, explaining code, summarising books, translating both
  ways, arithmetic, organising files, ordinary conversation, technical concepts,
  and tasks with a forbidden word. Every task carries a phrase its answer must
  contain, so an empty or vague answer cannot pass.
- Tests: 22 and 14.
- Details: `docs/AI_ENGINE.md`، و`docs/REQUIREMENTS-MATRIX-ABORAWYA.md` محدّث
  بحالة بنود المحرك.
- What it does not do: no conversation has been held and no task has been run,
  because the owner's Cloudflare keys are not in place yet.

## Patch 255-256 — المفاتيح والإضافات

- `secret_store.py` keeps the keys the services need, by name, with the service,
  the date added and the date last rotated. Everything the panel shows carries a
  masked tail only; the value leaves through `get()` alone, for the code that
  sends it. The file is 0600, and the module says plainly that this is file
  permissions and not encryption, with a real keyring as the next step.
- `plugin_registry.py` declares plugins as data — id, name, version, source, the
  permissions they want, installed or only listed — and carries no code. A plugin
  that asks for a permission the system does not know is refused; switching one on
  needs it installed and every permission granted; taking a permission back
  switches off every plugin that needed it. Nothing executes.
- Tests: 24 and 23.
- Details: `docs/PLUGINS_AND_KEYS.md`.
- What it does not do: no key has been used with a real service, no plugin exists,
  and the sandbox that would run one is a separate item.

## Patch 258-259 — قراءة ملف، وأول تشغيل

- `engine_files.py` is how a file reaches the engine: the name, size and kind
  first with no contents at all; reading needs an explicit yes for that exact
  file; only text, code and data kinds are read, and a PDF or an image is refused
  with a plain reason instead of sending bytes a model cannot read. The message
  carries a header, the text and the question, and a cut file says it was cut.
- `first_boot.py` is the first start: seven questions in a fixed order, each
  answer checked, and no finishing while a required one is missing. It never asks
  for a password and never keeps one — a password offered to it is refused — and
  the account step records only that the owner set one. Privacy starts off, and
  the engine question records the choice while saying the engine cannot answer
  yet.
- Tests: 24 and 26.
- Details: `docs/FIRST_BOOT.md`، و`docs/AI_ENGINE.md` for the file reading.
- What it does not do: no screen draws the questions yet, and no real machine has
  been through a first start.

## Patch 261 — تقارير الأعطال محلية أولًا

- `crash_reports.py` keeps a crash useful without keeping the owner's private
  details. The home path, any `/home/<user>` or `/Users/<user>`, bearer headers,
  `token=`/`password=`/`api_key=` pairs and any long unbroken run that looks like
  a key are taken out **before the record is written**, and the record says how
  many pieces went. The stack is redacted too and cut to its first twenty lines.
- The store keeps a capped number of reports, oldest dropped first, in a JSON file
  at 0600. Sharing is off: `share()` refuses without a yes for that exact report
  and says nothing was sent; with a yes it returns the redacted text only.
- Tests: 32.
- Details: `docs/CRASH_REPORTS.md`.
- What it does not do: nothing captures a real crash yet — this is the record and
  the store, not the hook that would notice a crash.

## Patch 263 — قنوات الإصدار

- `release_channels.py` keeps the three channels apart and makes a build climb one
  step at a time: Experimental takes a build whose three reviews are green and
  whose ISO hash is recorded; Beta needs it published and coming from Experimental;
  Stable needs it published and coming from Beta. A build never skips a step, and
  a refusal names the reason in Arabic.
- The book records which build sits in each channel with its hash, and every move
  a build made. It publishes nothing and uploads nothing: the release itself stays
  a separate act the owner hears about first.
- Tests: 23.
- Details: `docs/RELEASE_CHANNELS.md`.

## Patch 265 — صندوق رمل الإضافات

- `plugin_sandbox.py` answers what a plugin may touch before it touches anything:
  the plugin must be switched on, it must have declared the permission the ask
  needs, and a file must really sit inside a root the owner allowed — checked on
  the resolved path, so `..` and a symlink that points outside are both refused.
- A network ask needs a real host name: a URL, a host carrying credentials or an
  empty host is refused. The clipboard needs its own permission.
- Every answer is recorded with its reason and the report counts the refusals.
  It never opens a file, a socket or the clipboard.
- Tests: 24.
- Details: `docs/PLUGIN_SANDBOX.md`.
- What it does not do: this is a gate, not a kernel sandbox, and no plugin code is
  run anywhere yet.

## Patch 267 — حسابات بدون كلمات مرور

- `accounts.py` keeps what an account is and never what opens it: the service, a
  label, the user name, whether the owner signed in himself and when. The record
  carries `password_stored: false`, and there is nowhere in it for a password.
- A password, token or PIN offered to the module is refused with a message saying
  where a password belongs; any other extra field is refused too. The same service
  and user name twice is refused.
- Signing in is recorded as the owner's own act with a date; signing out clears it.
- Tests: 21.
- Details: `docs/ACCOUNTS.md`.
- What it does not do: nothing here signs in to anything, and it holds no
  credential to do it for the owner.

## Patch 269 — عقد الإضافة موثّق

- `docs/PLUGIN_API.md` writes down the contract that exists: the manifest fields
  the registry accepts, the fixed list of permissions, why a missing permission
  keeps a plugin off, what the sandbox allows per action and what it refuses, and
  what a plugin can never reach.
- It also states the limits plainly: there is no SDK package and no runner yet,
  and nothing executes a plugin.
- Docs only, no code change.

## Patch 270 — مزامنة اختيارية بلا حذف

- `sync_plan.py` plans a sync before anything moves: what would be uploaded and
  what downloaded, in the direction the owner chose. A conflict is never resolved
  by overwriting — both copies stay, one under a name that says which side it came
  from — and the plan has no delete action to give.
- `run()` refuses without an explicit yes and calls a transfer the caller passes
  in, so the tests use a recorder and nothing touches a network or a disk.
- Tests: 24.
- Details: `docs/SYNC.md`.
- What it does not do: there is no transport to any real storage service yet, so
  nothing has been synced anywhere.

## Patch 271 — وثائق المزامنة

- `docs/SYNC.md` says what a sync plan does: directions, a conflict that keeps both
  copies, no delete action at all, and the consent gate.
- Matrix: the sync row names `sync_plan.py` and still says there is no transport to
  real storage.

## Patch 272 — ما على الـDock وبأي ترتيب

- `dock_pins.py` holds the owner's dock: the order they gave, one entry per app, and
  a running indicator for each pinned app plus any running app they did not pin.
- A record carries its format, and an unknown format is refused instead of guessed.
- Tests: 23.
- What it does not do: it does not draw the dock. `bubble_layout.py` and
  `favorites.py` still own the screen.

## Patch 273 — إعادة ضبط بيانات تطبيق

- `app_data_reset.py` answers three questions: what is under the app's own folder,
  which permissions it holds, and what a reset would move. Absolute paths, `..` and
  the folder itself are refused, not repaired.
- Nothing is deleted: every removal goes to the caller's trash mover, and the report
  says `deletes: 0` by construction. `run()` refuses without an explicit yes, and a
  truthy string is not a yes.
- `revoke` takes one app's permissions away and leaves the others alone.
- Tests: 29.
- What it does not do: it does not touch the real filesystem or the real permission
  store; it plans and hands the moving to the caller.

## Patch 275 — لا نسخة صالحة إلا بعد فحص المحتوى والمانيفست

- `snapshot_verify.py` checks a snapshot record against what is really there. A name
  and a date prove nothing: every entry carries a SHA-256, and an entry with only a
  size makes the whole record invalid.
- `manifest_digest` covers the name, the timestamp and every entry in a fixed order,
  so a record edited after the fact no longer matches its own digest.
- Nothing is repaired. Missing, extra and changed files come back as lists for the
  owner; the module never writes over either side.
- Paths stay inside the snapshot: an absolute path or one with `..` is refused.
- Tests: 27.
- What it does not do: it does not read a disk or a backup target; it compares two
  records the caller hands it.

## Patch 277 — من أي checkpoint نرجع

- `checkpoint_pick.py` picks the newest checkpoint whose manifest was verified, and
  only that. An unverified checkpoint is never a candidate however new it is.
- A checkpoint dated after now is refused: a wrong clock is a reason to stop, not a
  reason to restore.
- Every checkpoint left out comes back with a reason, so the choice is not something
  the owner has to trust. A malformed record is reported, not fatal.
- Times are compared as instants, so an offset stamp and a UTC stamp sort correctly.
- Tests: 22.
- What it does not do: it does not restore anything. It answers with a name and a
  reason; the restore is a later step.

## Patch 279 — خطة الاستعادة

- `restore_plan.py` says what a restore would do to every path before anything is
  written: bring it back from the checkpoint, leave it alone, or move it to the
  caller's trash because it is not in the checkpoint.
- The checkpoint is checked first. If its manifest does not match its own contents,
  nothing is planned at all.
- Nothing is deleted: `deletes: 0` by construction, and the report writes one line
  for the local log. `run()` refuses without an explicit yes, and a truthy string is
  not a yes.
- Tests: 24.
- What it does not do: it does not restore a real machine and nothing shows the plan
  to the owner yet.

## Patch 281 — عميل الجيت واي

- `engine_gateway.py` is the other end of the gateway: one question, one answer, and a
  running count of the neurons it spent.
- The key rides in a header and never appears in a message or a `repr`. The daily
  allowance is a hard stop: when it is gone the engine says so and sends nothing.
- A 429 comes back as "wait this long", a withdrawn model as "withdrawn", and neither
  is retried blindly.
- Tests: 26. No connection is opened in the module; the tests answer with canned
  replies.

## Patch 282 — فحص الكتالوج

- `model_catalog.py` compares the models the engine uses with a catalogue fetched
  today: which are withdrawn (with the date), which are not in the catalogue at all,
  and which are fine.
- A replacement is only offered from the same family, and the caller decides.
- Tests: 22.

## جيت واي الذكاء الاصطناعي — شغال بنداء حقيقي

- `aburawy-ai-gateway` is a Worker on the owner's Cloudflare account with an
  `[ai] binding`, so no Cloudflare token is needed on the machine.
- 401 without the key, 429 above 30 requests a minute, `max_tokens` 512 a call.
- First real call: 7.4 seconds, 89 tokens, 9.32 neurons.
- Details: `docs/GATEWAY.md`.
- What it does not do: no account-wide rate limit, and text only for now.

## Patch 284 — سقف البنشمارك

- `benchmark_budget.py` gives a benchmark run its own cap (5,000 neurons) so the
  owner's chat keeps the rest of the day.
- A task is not started if its likely cost would cross the cap, and the estimate
  comes from what the run has already spent. The first version only asked "is
  anything left?" and overshot 30 by 7 neurons; the average fixes it.
- A failed task is recorded as failed and the run moves on. Nothing is retried to
  make a number look better.
- Tests: 25.

## Patch 285 — الفحص الأخير قبل التشغيل

- `prelaunch_check.py` compares the file on disk now with the file that was checked:
  a different hash is a refusal, a missing file is a refusal, and a check older than
  a day means "look again", not "go ahead".
- A size that changed on its own is refused too; the hash is the judge.
- Nothing reads a disk here: the caller hands in what it found.
- Tests: 24.

## Patch 287 — ملف يدخل الشات

- `chat_attachment.py` turns one file into one message the model can read, and
  refuses the three cases that would hurt: a type it cannot read, a file over 2 MB,
  and a document long enough to eat the context.
- A long document is cut at 8,000 characters and the cut says how much was left out,
  so nobody thinks they read the whole file.
- An oversized file is refused before the reader is called at all.
- Tests: 23. No file is opened here; the caller passes the reader.
- What it does not do: no PDF or Office extraction yet, and no images.

## Patch 289 — خمس حالات صادقة للحزمة

- `package_states.py` turns what the package tools reported into one of five states
  with a reason: installed, available, missing, unknown, blocked.
- "Available" needs a candidate. Without one, a package that is not installed is
  missing (a source was searched and had nothing) or unknown (nothing was searched),
  and those are different answers.
- "Blocked" wins over everything, including a candidate and an installed copy.
- The summary always returns all five keys, so nothing hides in a missing one.
- Tests: 26. No package tool runs here; the caller brings what it found.

## مرجع خريطة المنتج

- خريطة المالك الكاملة: `docs/Abo_Rawya_OS_Full_Product_Roadmap_2026-12-27.pdf`
  (SHA-256 `034c7784562e1d9a63887af0744f12ce061744a99a41adb42cd5f022c76458c0`).
- كل بند فيها مقابل الكود في `docs/REQUIREMENTS-MATRIX-ABORAWYA.md` (١٤٥ بندًا)
  مع الجدول الزمني المحسوب.

- P294: bill of materials module builds a deterministic package document from a package list: stable order, an unknown licence recorded as NOASSERTION instead of invented, a duplicate package with two descriptions refused, and a sha256 digest over the list that a later check can compare. 30 tests, triple QA green. No network and no filesystem read; the caller supplies the packages.
- P295: release signing key published. Public key in keys/, private key outside the repository, docs/SIGNING.md records name, both fingerprints, dates, custody, the one-key-per-application rule and that GPG does not remove the Windows SmartScreen warning. The v1.3 SHA256SUMS.txt is signed and verified on the branch after upload (good signature, unchanged file digest).
- P296: private key guard. scripts/check_private_keys.py refuses a real private key block (BEGIN, END and a base64 body of at least 200 characters) and leaves scanner sources alone; the first version flagged scripts/privacy_gate.py and was corrected rather than allowlisted. .github/workflows/private-key-guard.yml runs it on every push and pull request. docs/SIGNING.md records the private key path, that it is outside the repository, and that its permissions are 755 because the work environment refuses chmod.
- P297: signature check binds a verification report to the pinned signing subkey fingerprint and to the document digest: bad, expired, unknown key, another key, a short key id, a non-sha256 digest and a signature over different bytes are each refused with a reason. 27 tests, all checks green. No gpg call inside the module; the caller verifies.
- Work map updated for the owner's actual machine (laptop, i7 11th gen, 16 GB single channel, RTX 3050 plus integrated, USB 3 stick): GPU passthrough removed as impractical, FPS measured bare metal instead of in a VM, dual boot on the internal disk dropped in favour of booting from external media, and the signing item closed as free with GPG.

- P300: private key custody corrected. chmod is silently ignored on /workspace (fuse.rclone with allow_other and fixed modes): the command exits 0 and stat still reports 755, while the same call on /tmp and /home/sandbox returns 600 and 700. The working private key moved to /home/sandbox/abo-keys with directory 700 and file 600 on ext4, signing was re-tested from there, and the world-readable copy under /workspace was removed. A symmetric AES256 backup lives at /workspace/keys/private/abo-rawya-release-signing-secret.asc.gpg with the passphrase only in the vault, round-trip verified before the passphrase file was handed over and deleted. docs/SIGNING.md records the attempt, the exact failure, what was done and what remains: the working copy is on scratch storage, so a rebuild needs an owner-mediated restore from the encrypted backup, and the vault copy link expires seven days after creation.

- P302: shares between host and guest decided before the machine starts. `vm_share.py` turns a request into a plan with a name, a path, a mount point and a direction, or refuses it with a reason: the root, the whole home directory and the system directories are never shared, writing needs an explicit opt-in and is refused for system paths, `..` is refused and the path is normalised, the tag is cleaned and truncated, a duplicate tag refuses the whole plan, and the clipboard direction is one of both, to-guest or from-guest. `arguments()` emits the `-virtfs` arguments in a stable order with `readonly=on` for read-only shares. 33 tests, all checks green. No disk is touched and no machine is started; the caller applies the plan.
- P303: a Windows program in its own window on the Linux desktop. `win_window.py` builds one RemoteApp window per application over FreeRDP — the guest keeps the program and the host only draws the window, which is the route that survives a laptop with one GPU and no passthrough. A plan needs a running guest, a valid address, a user, remote desktop enabled inside Windows, and an absolute Windows program path; it returns the `xfreerdp` command and the `.rdp` file, and a duplicate window name refuses the whole plan. No password is ever part of the plan: a password, passwd, pass, secret or pin key refuses it, the `.rdp` file asks for credentials, and no `/p:` argument is ever built. 49 tests, all checks green. No connection is made here; the caller connects.
- Work map rows corrected: Windows-in-a-window and host/guest sharing move from not-started to partial with the modules and tests as evidence, and the matrix counts follow (٣٩ implemented, ٨٤ partial, ٧ not started, ١٥ governance).

- P305: the games priority matrix as a judgement, not a forum quote. `games_matrix.py` takes one row per game (anti-cheat, how it runs on Linux, frame rate and where that number came from) and returns a ranked matrix or refuses it with a reason. A kernel-level anti-cheat is refused as playable whatever the row claims, and a frame rate is only accepted when it was measured bare metal: a number with no place, from a VM, or carried over from Windows refuses the row. A duplicate name refuses the whole matrix, `measurement_plan()` lists the playable games still owed a number in matrix order, and the ranking puts playable first, then the state, then measured before unmeasured, then the higher number. 42 tests, all checks green. Nothing is launched and no network is touched.
- P306: a live stick that keeps changes, planned before anything is written. `live_usb.py` refuses a device that is not marked removable or is mounted, refuses an ISO path that is not an absolute `.iso`, requires the image plus eight reserved megabytes plus at least one gigabyte of persistence, refuses a label that is not letters, digits and hyphens within sixteen characters, and accepts only ext4 or ext3. `steps()` returns the commands in order as data: `dd` with `conv=fsync`, `sync`, `parted mkpart`, `mkfs`, `tune2fs -L`, writing `persistence.conf` inside the area, and `umount` last so nothing stays mounted. 40 tests, all checks green. No device is opened and nothing is written.
- Work map rows corrected: the games priority matrix and the portable live USB with persistent storage move from not-started to partial with their modules and tests as evidence, and the matrix counts follow (٣٩ implemented, ٨٦ partial, ٥ not started, ١٥ governance).

- P308: a machine written down once, with the versions any measurement ran on. `hw_record.py` refuses a record without a BIOS version, a kernel version, a CPU name or a positive RAM figure, keeps the graphics list sorted so its order cannot change the answer, and gives the whole record one SHA-256 over the canonical facts. `compare()` separates two different things: the same machine with a changed BIOS or kernel is drift that needs a re-test, while a changed CPU, RAM amount or graphics list is a different machine whose comparison is not valid. 39 tests, all checks green. Nothing reads `/sys` and no `dmidecode` runs; the caller gathers the facts.
- Work map corrected: the system/file restore row said not-started with no restore code, which was stale — `file_restore` plans and applies a verified file set behind a confirmation digest, `snapshot_restore` joins a recorded snapshot to that plan, `restore_verify` reports what an interrupted restore left, and `restore_plan` compares a checkpoint with the machine. The row is now partial, with a full system restore from boot media still missing. The hardware compatibility row moves to partial with `hw_record` and `hw_compat` as evidence, and the matrix counts follow (٣٩ implemented, ٨٨ partial, ٣ not started, ١٥ governance).

- P310: a package is accepted only when the file, the record and the key agree. `package_sign.py` checks the digest the bill of materials recorded against the digest the caller computed, then requires a good signature from a full forty-character fingerprint that appears in the trusted list the caller supplied. Each failure gets its own reason — unsigned, bad signature, unknown key, short key id, file that does not match the record — and the key is checked before the digest so a package signed by a stranger reads as a trust problem rather than a file problem. `summary()` refuses the whole set when one package is refused. 34 tests, all checks green. No gpg or dpkg-sig runs inside the module; the caller brings the signature verdict and the digest.
- Work map row corrected: SBOM and package signing moves from not-started to partial, with `sbom` and `package_sign` as evidence and the real signature verification left with the caller, and the matrix counts follow (٣٩ implemented, ٨٩ partial, ٢ not started, ١٥ governance).

- P312: the machine check as a standalone tool. `hw_check.py` reads the CPU flags, the memory, the graphics cards, the chassis type, the Secure Boot variable and the free space from the machine itself, then answers per purpose — boot, install, VM, games, passthrough — with a reason and a summary, exit code 0 or 1, and `--json` for the raw facts. Every reader takes its root from one `ROOT` variable, so 52 tests run against a fake tree and none of them needs a real machine. One correction on the way: the first version dropped the integrated card because it reports no memory of its own, which refused passthrough on a desktop with two cards; the discrete/integrated split now looks at every card and only the games verdict uses the measured memory.
- The hardware compatibility portal is live: a Worker named `aburawy-hw-check` serves one Arabic page that reads what the browser can see, asks the few things it cannot, and answers per purpose with a reason. The check itself is available on its own at `/hw_check.py`, served byte-for-byte from the repository file, so somebody who only wants the check downloads one file instead of any package. No existing Worker was touched.
- Work map row corrected: the hardware compatibility portal moves from not-started to done with the live page and the standalone checker as evidence, and the matrix counts follow (٤٠ implemented, ٨٩ partial, ١ not started, ١٥ governance).

- P314: the gate a full restore has to pass before it starts. `restore_gate.py` refuses a whole-system restore without verified boot media, refuses any restore without a verified snapshot digest, refuses below eight gigabytes free, refuses while another restore is already running, and requires the first eight characters of the snapshot digest typed back as the confirmation word. A file restore skips the media requirement and keeps every other check, and `steps()` returns the order as data up to the final reboot. 36 tests, all checks green. Nothing is written, deleted or mounted here; the module answers whether a restore may begin and why not.
- Work map row updated: the restore row now names `restore_gate` with the other four restore modules, and the one thing still missing is spelled out — running a whole-system restore on a real machine from boot media.

- P316: a Windows program gets an icon, not just a command. `win_launcher.py` turns a window plan into a `.desktop` entry as text: the file name is a slug of the label, a label that is empty, carries a newline or starts with `=` is refused so nobody can inject another entry line, an absolute path as the first argument is refused, `..` in an icon path is refused, and an entry that would overwrite an existing file is refused outright. Arguments containing spaces are quoted so a Windows path with a space survives. 46 tests, all checks green. No file is written here; the caller writes the text.
- Work map row updated: Windows-in-a-window now names both halves, the connection plan and the desktop entry, and the one thing still missing — wiring them into the desktop on a machine with KVM and Windows.

- P318: a frame rate is only a number when it can be repeated. `fps_run.py` records one measurement (game, card, driver, average, one-percent low, settings, resolution, minutes, where it ran) or refuses it: the place must be bare metal, the one-percent low may not sit above the average, the resolution has to be written as width times height, the settings come from a fixed list, and the run has to last at least a minute. The whole record carries one SHA-256 so a later edit shows. `compare()` refuses two different games or two different settings and otherwise reports the average and one-percent low gap and whether the driver changed. 46 tests, all checks green. No game is launched and no counter is read; the module judges the measurement it is handed.
- Work map row updated: the games priority matrix now names the measurement recorder beside the matrix, with what it refuses and what it compares, and the real number still waiting on the machine.

- P320: the engine waits its turn before it calls. `call_pace.py` answers one question before every gateway call — may it go now, how long to wait, or is it refused — from the calls already recorded: a three second gap between calls, six calls a minute, the ten thousand neuron daily ceiling that resets at midnight UTC, and a five thousand neuron cap for the benchmark so the chat keeps a share. A benchmark at its cap never refuses the chat. `remaining()` reports what is left of the day, of the benchmark share and of the minute, and `describe()` gives one Arabic line. 48 tests, all checks green. Nothing is sent, waited for or counted inside the module; the caller brings the ledger and the module judges.
- Work map row updated: the assistant row now names the pacing module beside the gateway client, with the four limits and the one thing still missing — the wiring between `call_pace` and `engine_gateway`.

- P322: the gateway asks before it sends. `engine_gateway.Gateway` now takes an optional gate and an optional recorder: before a call it asks the gate whether the call may go, and a refusal comes back marked as gated with the pacer's reason and wait time, without touching the network or the spend; after a call it reports the neurons and the kind to the recorder. With no gate the client behaves exactly as before and its 26 existing tests pass untouched. The wiring exposed a real defect: `call_pace` refused a fractional neuron count, and a real call costs 9.32 neurons, so the first real call would have been refused as a bad ledger; the ledger now accepts a fraction and still keeps time in whole seconds. 34 tests across the new wiring file and the ledger, the full suite runs 2939.
- Work map row updated: the assistant row now says the wiring is in place and names what is still missing — the desktop caller that supplies the clock and the ledger, and one real call recorded through the gate.

- P324: the ledger the pacing needed. `pace_ledger.py` keeps the calls on disk — one small JSON object per line, appended and never rewritten, so a crash costs the last line and not the whole day — and reads the clock the desktop would otherwise have to supply by hand. `read()` returns the calls it can judge and counts the lines it cannot, and a broken line is skipped rather than allowed to block every call for the rest of the day. `record()` writes one call down and hands it back; `gate()` and `remaining()` answer from the file through `call_pace`, so the pace and the caps stay in one place and the remembering stays in another. It opens only the path it was given. 44 tests against a temporary folder, the full suite runs 2983.
- Work map row updated: the assistant row now names the ledger beside the pacing module, and the one thing still missing is spelled out — the desktop caller that supplies the clock and the ledger.

- P326: one call to build the engine's connection. `engine_session.py` joins the three modules that knew different things — the gateway that sends, the pacer that judges, the ledger that remembers — so the desktop makes one call instead of keeping three in step. `default_path()` puts the ledger under the user's own state folder, `prepare()` creates that folder on the first run and refuses a path whose parent is a file, `session()` hands back a gateway whose gate and recorder come from the ledger on disk, and `status()` gives the panel the gate, what is left of the day and how many lines could not be read. 32 tests against a temporary home, the full suite runs 3015. Nothing is sent here and the clock is handed in.
- Work map row updated: the assistant row now names the session builder and says what is actually left — one real call from that session with its neurons, with the caller supplying the function that sends with its key.

- P328: an error says what it is and what the fix is. `error_guide.py` turns a report into three things — what happened, why, and the steps back — in Arabic, for five known errors: a protection program that removed a file, a missing DLL, a refused permission, a missing path, and a wrong version. Where a DLL is involved the answer names the official package and vendor, never a download site. A report that matches nothing gets "مش عارف السبب بالظبط" with the nearest likely cause and one safe next step, and the tests check it invents no repair command and no file name. The module carries no network code at all, and every answer is checked against an allowlist of vendor domains before it is returned, so a download link raises instead of printing. A removed protection or game file is named with its original place and comes back from the quarantine, the program's own file check, the official installer, or sfc/DISM for system files. 60 tests, the full suite runs 3075.
- Work map row added for the owner's request: error messages explained to a normal user, partial, with the interface that shows the answer still missing. Counts follow: 146 items, 40 implemented, 90 partial, 1 not started, 15 governance.

- P330: the explanation gets a shape the interface can draw. `error_panel.py` turns a guide answer into a window as data — a title, a headline, the blocks (cause, numbered steps, official source when there is one), the buttons, the paragraph the owner copies and a size that follows the text between a floor and a ceiling. Buttons are only actions the app can take: copy, open the folder the answer names, close; a test refuses a label that offers to fix or download. `summary()` gives the same answer as one line for a notification. 38 tests, the full suite runs 3113. The window that draws this stays thin, and no window is opened here.
- Work map row updated: the error-message row now names the panel beside the guide, and what is left is the drawing itself — a Qt window on the desktop.

- P332: an update that can be taken back. `update_transaction.py` answers whether an update may start, in what order it runs, and how it goes back. It refuses without a verified snapshot of the version running now, refuses a target that is not newer (1.10 counts as newer than 1.9 because versions are compared as numbers), refuses a manifest where one file has no sha256, refuses when free space is under the package plus a 512 MB reserve, and refuses a second update while one is running. `rollback()` returns to the snapshot only when that snapshot is verified and belongs to the previous version. The order is data: snapshot, stage, verify, swap, post-check, and the way back last. 53 tests, the full suite runs 3166. Nothing is written, downloaded or swapped here.
- Work map row updated: the atomic update row now names the transaction beside the atomic-write store, and says what is still missing — the execution itself is not wired to anything on the machine, and no real update has run.

- P334: a manifest is trusted only when the signature covers this exact manifest. `update_manifest.py` canonicalises the manifest into one exact text (sorted keys, no spaces, UTF-8) and takes its sha256, so reordering a key cannot slip past the signature; it refuses unless the signature covers that digest, comes from a full forty-character fingerprint in the trusted list, and the verdict the caller brought from gpg is good. It also refuses an origin that is not https on a known release host, a version that is not numbers, a channel outside stable/beta/experimental, and a file without a path, a size or a sha256; when the caller brings computed digests, each file is compared and the refusal names the file that does not match. 51 tests, the full suite runs 3217. Nothing here downloads or verifies a signature cryptographically.
- Work map row updated: the signed-update row now names the manifest verifier beside the CI artifact check, and says what is still missing — the gpg verdict comes from the caller, and no real update has been accepted this way yet.

- P336: a release note built from the work, not from memory. `release_notes.py` builds a note with three sections in order — features, fixes, known issues — from entries the work already produced. Every feature and fix must point at its work with a patch number or a pull request reference, the same line cannot appear twice in any section, and a stable note refuses to exist while something blocking is still open; the version must be numbers and the channel one of the three. The result is data plus the markdown text somebody pastes into a release page. 40 tests, the full suite runs 3257. The first attempt (#195) had its third check cancelled after fifteen minutes and the run would not re-run, so the same two files went up on a fresh branch (#196) rather than merging on an unfinished check.
- Work map row updated: the release-notes row now names the note builder beside the running documents, and says what is still missing — no release has been published with notes built this way.

- P338: the state after the power went out. `interrupt_recovery.py` reads the journal an operation left (kind, phase, snapshot, staging folder, free space) and answers what state the machine is in and the safe order of steps. The phase decides the danger: before the swap nothing has been applied, so discarding the staging and starting again is safe; during the swap the files are half old and half new, and the answer is verify every digest first, then either finish or go back to the snapshot. A swap with no verified snapshot comes back as unknown with one instruction — touch nothing and bring the decision to the owner — and the tests check it guesses nothing. A disk near full stops the recovery and the first step is to free space. 43 tests, the full suite runs 3300. Nothing is deleted, mounted or written here.
- Work map row updated: the interrupted-recovery row now names the module beside the recovery guide, and says what is still missing — no real interruption has been tested, and the journal itself is written by the caller.

- P340: a picture is checked before it is sent. `image_attachment.py` decides whether an image may go as it is, may go after a scale, or may not go: only png, jpeg and webp are accepted and anything else is refused by name, the byte ceiling and the pixel ceiling are both checked, and when a scale is needed the answer carries the factor and the new size while the caller does the resizing. 41 tests.
- P341: a voice note is checked, and what leaves is said out loud. `voice_input.py` answers two questions before a recording goes anywhere — may it go, and what exactly leaves when it does: five accepted formats, a two minute and ten megabyte ceiling, a recording over the limit is not cut in secret but the plan says how many seconds may go and how many are dropped, and the disclosure names what leaves, where it goes, how long, how big and that nothing is kept. 39 tests. The full suite runs 3380.
- Work map row updated: the conversation row now names the image and voice checks beside the text and file handling, and says what is still missing — search, and the wiring of images and voice to the gateway.

- P343: the engine can find an old line, and it finds it on this machine. `chat_search.py` reads Arabic the way people type it — the diacritics, the tatweel, the alef shapes, the ى typed for ي and the ة typed for ه do not decide a match — and a line only matches when every word of the query is in it. The best line comes first: more of the query, then more hits inside the line, then the newer one. The answer carries a window around the match rather than the whole history, keeps twenty by default and fifty at most, and says when it cut. Nothing opens a socket, reads a file or searches the web. 50 tests.
- P344: what the owner put in the chat box becomes one message, and nothing is dropped in secret. `chat_message.py` takes the typed line and whichever of a file, a picture and a voice note came with it, sends each through the check it already has, and returns one message for the gateway plus the parts that were refused with the reason their own check gave. A refusal of one part does not throw away the rest, and when nothing is left it sends nothing and says so. 43 tests.
- P345: the composer sits in front of the gateway. `chat_send.py` is the one call the chat panel makes: it composes with `chat_message`, asks the gateway with the composed turn, and reports both halves. What was refused never reaches the gateway and still comes back in the answer so the owner is told; a gateway that says no is passed on as it said it, with no retry; and when nothing is left to send the gateway is not called at all. 35 tests. The full suite runs 3508.
- Work map row updated: the conversation row now names the search, the composer and the send path, and says what is still missing — the real call with the token has not been made on the machine since the wiring.

- P347: going back to a checkpoint is planned before anything moves. `rollback_plan.py` reads the checkpoint and answers what the way back would do: a file the change edited is put back, a file the change created is removed, a file it left alone is not touched. A file that changed after the checkpoint is not put back behind the owner's back — it comes back as needing his word with what would be lost named — and a checkpoint with no verified digest for an entry cannot restore that entry. The plan walks the reverse of the application order, and it moves no file, deletes nothing and touches no disk. 33 tests.
- P348: what a plugin needs before it runs, answered before it runs. `plugin_runner.py` checks the manifest against `docs/PLUGIN_API.md` first, then answers in order: installed is not the same as switched on, and every declared permission has to be granted, with the missing one named. Each step that touches anything carries the gate it must pass, and the module loads no code, starts nothing and opens nothing. 36 tests. The full suite runs 3577.
- Work map rows updated: the rollback row now names `rollback_plan.py` and says the planning is there but no real rollback has been executed on files; the plugin row now names `plugin_runner.py` and says the SDK and the real execution are still missing.

- P350: a profile for the machine that is actually in front of the owner. `performance_profiles.py` picks one of three profiles from the facts — memory, the number of memory sticks, the graphics card and the disk — and not from a model name. One stick of memory is its own fact: the answer says single-channel is slower instead of pretending the total is all that matters. A missing fact is not guessed: the answer comes back as unknown with what is missing named, and no settings are applied. The module writes nothing; it returns the settings for the caller. 33 tests. On the machine the owner chose (16 GB on one stick, RTX 3050) it picks balanced and says why.
- P351: the shelf of add-ons on this machine. `plugin_store.py` checks every entry against the contract, refuses a bad entry by name without poisoning the shelf, and refuses a duplicate id. A search for a permission nobody named is refused rather than answered with an empty list. Installing is a decision, not an action: it says whether it may be installed and, when it may not, which permission is missing. Nothing downloads or installs anything. 34 tests. The full suite runs 3644.
- Work map rows updated: the first-boot row now names the performance profiles and says the settings have not been applied on a real machine; the add-on store row now names the shelf and says downloading and real installation are still missing.

- P353: the four checks before an install, answered as one verdict. `install_preflight.py` puts the power, space, backup and firmware halves together: blocked only for a real hazard (a battery under 40%, or less free space than the install needs), attention for what the owner should see (on battery at all, no verified backup, an old backup, Secure Boot on, a firmware mode that is not UEFI, a fact that could not be read), ready otherwise. A missing fact is named and never counts as a pass. 35 tests.
- P354: the DNS, gateway and TLS checks inside a Windows guest, planned and judged. `vm_net_checks.py` orders them nearest to furthest — gateway, then name resolution, then TLS — carries each command, expectation and timeout as data, and reads the results: no gateway is the network, no resolution with a working gateway is the resolver, a failed handshake after both is usually the clock or the certificate. A check that was not run comes back unknown and is not a pass. 31 tests. The full suite runs 3710.
- Work map rows updated: the pre-install row now names the power/firmware reader and the single verdict, and says the check has not run on a real machine; the guest network row now names the three checks and says they have not run inside a real VM.

- P356: a hundred templates that are actually usable, and honest about what they are. `theme_catalog.py` builds ten families by ten palettes, deterministic — the same ids and the same settings every time — and every entry carries colours, radius, motion, density and its measured text-on-background contrast. A pair under the readable ratio is flagged rather than shipped quietly, and a customisation is checked key by key: an unknown key or a colour that is not a hex colour is refused, not stored. These are settings, not artwork, and the module says so. 35 tests.
- P357: what mirrors in an Arabic window, and what must never mirror. `rtl_mirror.py` covers the shape after `rtl_apply` has set the direction: a table mirrors its column order so the first column ends up on the right, a dialog mirrors its button order, a list and a window mirror their scrollbar side, and a chevron turns while a play triangle, a logo, a clock and a check do not. Numbers, paths, digests and clocks never mirror. The module changes no widget; it returns the steps with their reasons. 33 tests. The full suite runs 3778.
- Work map rows updated: the templates row now names the catalogue and says there is no visual preview of an applied template; the RTL row now names the direction module and the mirror rules and says no Arabic window has been seen after applying them.

- P359: the applications the system promises, against the ones the build declares. `suite_check.py` holds the promise as data — seven categories with what is required and what is optional — and checks it against `config/package-lists`. A missing package means it is not in the declared list, not that it is not installed, and the answer says so. Nothing is added or installed. 25 tests. The full suite runs 3803.
- Finding, not fixed here: against the declared list today, ten required packages are missing across all seven categories — no LibreOffice, Okular, VLC, Ark, KeePassXC, Déjà Dup, and no git/gcc/python3-dev. The list today carries KDE, Wine, QEMU, clamav and nemo. This is a fact about the declared list, not about the built image, and the decision belongs to the owner: add the packages, or change the promise to match what is built.
- Work map rows updated: the office/media/backup row and the developer row now name `suite_check.py` and record the finding, with the decision left to the owner.

- P361: whether a window still fits once the scale goes up. `hidpi_fit.py` answers the question `display_scale` leaves open: at 150 or 200 percent the window's minimum size against the screen it will be drawn on. Three answers, not two — it fits, it fits only with scrolling, it does not fit at all — and the overflow in pixels comes with it. `best_scale` returns the largest of the three scales at which a given window still fits. 29 tests.
- P362: the last gate before anything writes to a disk. `disk_write_guard.py` is the third half `partition_plan` says it does not invent: no write without the owner naming the exact device, the destructive actions also need his own words for that action matched exactly, the disk the running system sits on is refused whatever was confirmed, a disk holding another system waits for the dual-boot decision, and an unknown disk state is refused rather than assumed safe. 31 tests. The full suite runs 3863.
- Work map rows updated: the user-disks row now names the guard, the HiDPI row now names the scale module and the fit check, and the package-state row records that all five states are already covered and what is missing is a real read of the source on the machine.

- P364: the promised application suite is now in the build list. The owner's decision was that the map is the reference and the build matches it, so `config/package-lists/rawya.list.chroot` now declares the office, PDF, media, archive, password-manager, backup and developer packages the work map promises: libreoffice-writer/calc/impress, okular, poppler-utils, vlc, ark, zip, unzip, keepassxc, deja-dup, rsync, git, python3-dev, gcc, make and gdb. Running `suite_check.py` against the list afterwards comes back complete: all seven categories, zero required packages missing. The two work-map rows moved from partial to done (146 items: 42 done, 88 partial, 1 not started, 15 governance; open 89).
- The size of the addition is not measured here: exact package sizes come from the archive metadata on the build machine (`apt-get -s install ...` prints them), and no number is guessed in this repo.

- P365: the work map gained its own section for self-maintenance — detection, diagnosis, repair, attempts and rollback, self-development, interface and one loop — sixteen rows with a named module for each, so the phase can be built and tested one module at a time instead of as one promise.
- P366: the snapshot the rest of self-maintenance reads. `health_snapshot.py` takes four sources (failed services, broken packages, the last boot, disk space) and turns each into facts with a state, or "not known" with the reason. A source that could not be read is not known, never empty. Every parser is bounded and total: bad input is not known, not an exception. It decides nothing and runs no command. 34 tests.
- P367: telling a real fault from noise. `fault_detector.py` reads the snapshot and separates a fault (a unit still failed, a package needing repair, a disk under the floor, a boot that did not finish), noise (a unit that failed and came back, a disk low but above the floor) and a gap (a source that could not be read). A gap is not a fault and not a pass: no fault with a gap is `unknown`, not `quiet`. 27 tests.
- P368: today against last time. `health_baseline.py` stores the state counts as a baseline and compares a new snapshot with it: better, same, worse, or no baseline. Gaps travel with the comparison and never count as an improvement. 28 tests. The full suite runs 3952.
- P369: where the fault is. `fault_locator.py` maps a finding to one kind of component by one explicit rule each — a unit is a service, a package is a package, a mount path is a mount, the boot is the boot. A path is only as good as its source: evidence when supplied, convention for the standard unit directory, nothing when neither applies. A name matching two kinds is ambiguous with both candidates listed, and a name matching nothing says the place is not known. It reads nothing and hands back a read-only next step. 49 tests.
- P370: why it broke, with a confidence. `fault_cause.py` states a cause only when a named rule matches the evidence: no space, a busy port, a broken dependency and a failed dependency unit are high; a refused permission and a recent config change are medium; two equally strong explanations drop to low with both listed rather than one picked silently. No match means "the cause is not known" with the closest hint and a safe step. 42 tests.
- P371: the page the owner reads. `fault_report.py` turns the three answers into one Arabic report — what happened, where, why, what is still unknown, and read-only steps — with a separate section for the unknowns so they cannot be read as success, secret-looking lines dropped before assembly, and the owner's word required before any repair. Plain text, markdown and a one-line summary. 49 tests. The full suite runs 4092.
- Work map rows updated: the detection, location and cause rows now name their modules and say plainly that no real machine read is wired yet; the Arabic report row moved from partial to done, because the report is pure formatting over the three answers and needs nothing from the machine (162 items: 43 done, 103 partial, 1 not started, 15 governance; open 104).

- P373: the repairs allowed by name. `repair_catalog.py` holds five repairs and nothing else: restart a service, repair a package, clear a cache, fix a setting, restore a snapshot. Each entry carries what it needs, what it touches, its risk, whether it can be undone and whether the owner must name that exact action. Targets are bounded: a cache clear refuses anything under `/home`, `/root`, `/media` or `/mnt` even when the path looks like a cache, a setting fix must be under `/etc`, a unit name may not carry a path. An id outside the catalogue is refused, never turned into a command. 47 tests.
- P374: the gate in front of every repair. `repair_guard.py` lets the forbidden list beat everything — the owner's data and disks, any delete action, turning off security updates, anything that costs money — requires a verified snapshot for a setting under `/etc`, and requires the owner's word to name the action itself: a general "go ahead" or a word for a different action is refused and named in the reason. 38 tests.
- P375: a repair as ordered steps. `repair_plan.py` writes six steps — snapshot, verify it, apply, check, compare with the before-state, ledger line — and writes none of them when the guard refuses. A worse after-check means rollback from the verified snapshot, not a second repair; an unclear check stops instead of rolling back blindly. 46 tests.
- P376: a log that cannot be quietly edited. `repair_ledger.py` chains every attempt to the one before it with a SHA-256 fingerprint, so a changed verdict, a removed line, a reordered pair or a changed pointer each break the chain at their own line, and verification says where. Reading a stored log refuses a malformed line instead of skipping it. 43 tests.
- P377: two failures is a stop. `repair_attempts.py` counts per action: two real failures stop the loop, ask for a rollback and a report to the owner. A success clears that action's count and a stop clears nothing; an attempt that did not finish counts as neither, so it can never be read as evidence that a repair works. 44 tests.
- P378: going back, from a verified snapshot only. `repair_rollback.py` is the one place that decides whether a rollback may happen: a recorded failure behind it, a verified snapshot, a safe file plan from `rollback_plan`, and for the whole system the `restore_gate` requirements of media, space and the typed word. A running loop gets no rollback. 37 tests. The full suite runs 4347.
- Work map rows updated: the repair catalogue, the guard, the ledger, the attempt counter and the rollback row moved from partial to done; the repair-plan row stays partial because the plan is written and tested but its steps have not run on a machine (162 items: 48 done, 98 partial, 1 not started, 15 governance; open 99).

- P380: updating the system's own components. `self_update_plan.py` puts the signed manifest (`update_manifest`) and the transaction order (`update_transaction`) in one place, and adds the cap the owner set: a self-update starts on his word naming the version, never on the system's own initiative. A refused manifest, an unverified snapshot or too little room all mean no plan, and bad input from either module comes back as a refusal with its reason instead of an exception. 36 tests.
- P381: the cap on its own. `self_update_gate.py` holds it separately so no other path can quietly skip it: no word means no update, the word names the version exactly, a beta or experimental channel must be named too, a downgrade is refused because a rollback has its own path, and a word already spent on that version cannot be replayed. 33 tests.
- P382: judging the update after it lands. `self_update_verify.py` reads the checks that ran and answers keep, go back, or we do not know. A check that did not run is unknown rather than green, one failed check is enough to go back with the failing names reported, and no checks at all is unknown — a silent update is exactly the failure this module exists to catch. Going back is built as a request to `repair_rollback` with the verified snapshot and the trigger recorded as a worse check. 38 tests. The full suite runs 4454.
- Work map rows updated: the signed-manifest update row, the owner-word cap row and the post-update verification row all moved from partial to done (162 items: 51 done, 95 partial, 1 not started, 15 governance; open 96).

- P384: the maintenance screen as data. `maintenance_panel.py` builds one screen from the answers that already exist: a headline, rows for the verdict, the fault count, the known places, the known causes, what is unknown, the last attempt and whether the loop stopped, each with its own state. Buttons are show, copy and close only, and `check_button` refuses any label that offers to repair, restart, install or delete. A gap without a fault shows as unknown, never as fine. 39 tests.
- P385: the page for the whole maintenance state. `maintenance_report.py` always writes six sections — state, faults, repairs from the ledger, self-update, what is unknown, what needs the owner — and a section with no answer says so instead of disappearing. Secret-looking lines are dropped before assembly, and no repair is claimed unless the ledger recorded it. Plain text, markdown and a one-line summary. 46 tests.
- P386: one pass of the loop. `maintenance_loop.py` walks the stages in a fixed order — detect, locate, explain, guard, plan, budget, check, ledger — and names where the pass stopped and why. A skipped stage is marked skipped rather than passed, a stop is a stop, and nothing counts as repaired unless the after-check passed. The pass always ends with a ledger line, even when it ends in "we do not know". 36 tests. The full suite runs 4575.
- Work map rows updated: the Arabic maintenance screen, the owner report and the single loop moved from partial to done, and section ٢٢ now carries its own closing line: sixteen rows, fifteen done, one partial because the repair plan's steps have not run on a machine (162 items: 54 done, 92 partial, 1 not started, 15 governance; open 93).

- P388: dropping something on the island means one of three things and nothing else. `island_drop.py` names the targets — a task for text, a preview for a file, an open for a link — and each target takes only its own kind; anything else is refused with its reason instead of being quietly converted. A file is only shown, reading goes through `drop_consent` so the yes is per action and per file and it goes stale, and a path that is not absolute or too long is refused. The module opens, reads, moves and deletes nothing. 40 tests. The existing `tests/test_island_drop.py` (a PyQt widget test) was left untouched; this patch's test is `tests/test_island_drop_targets.py`.
- P389: the companion's side of the same question. `mascot_drop.py` answers a drop on the mascot: files only, preview without reading, reading only with the owner's yes for that exact file, and a delete that is a trip to the bin with a thirty-day window rather than a removal. The mood follows what is happening (looking, reading, moving to the bin, waiting for the owner's decision), and nothing here opens, reads, moves or deletes. 39 tests. The full suite runs 4652.
- Work map rows updated: the drag-and-drop row now names the consent module and both sides of the drop, and says plainly what is still missing — the companion's own drop handler in `mascot.py` still uses a plain message box and does not go through `mascot_drop`, so the row stays partial rather than claiming an interaction that has not been wired (162 items: 54 done, 92 partial, 1 not started, 15 governance; open 93).

- P391: the drop question reaches the policy before it reaches a window. `mascot.py` now asks `mascot_drop.receive` first and shows the policy's own line in the dialog; the owner's answer becomes a `drop_consent.answer`, so a read only happens when the policy says `preview_and_read`, a delete only when `mascot_drop.confirm_delete` says deleted (and the message says the file can come back for thirty days), a path the policy refuses never reaches a window, and cancelling touches nothing. The widget keeps its own small mood set and maps the policy's mood onto it. 7 tests in `tests/test_mascot_drop_wiring.py`, a fake drop and a fake message box. Full suite 4659 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK.
- The first upload of `mascot.py` through the web editor duplicated the class block (632 lines instead of 462, `class Mascot` twice). The blob was compared with `git hash-object` before merging, a second commit on the same branch replaced it, and the merge happened only after the blob matched (`cd33d06`). No force push and no history rewritten.
- Work map rows updated: the drag-and-drop row moved from partial to done, with the caveat written into the row itself — the wiring is tested offscreen in Qt, not by a real mouse drag on a real desktop (162 items: 55 done, 91 partial, 1 not started, 15 governance; open 92).

- P393: the three promises about a file the owner picked. `preview_confirm.py` keeps a preview to metadata only (name, size, when it changed — the answer has no field that could carry the contents), makes a read need `drop_consent`'s yes for that exact file (another file's yes, an old one, or a yes to delete does not count), and only offers a delete as recoverable when it really can be: a regular file, on the bin's own filesystem, not already inside it. Where that does not hold it says why instead of promising a bin that cannot take it. Nothing is opened, read, moved or deleted. 34 tests.
- P394: what a real window needs at 150 or 200 percent, measured. `window_measure.py` takes the widget's own size hint at each scale with the font scaled first, puts the font back the way it found it, and hands the numbers to `hidpi_fit`, so the answer is about the window the owner will see rather than a number someone typed. A measured example: the Arabic maintenance line needs 315px at 100%, 460px at 150% and 629px at 200%, so a fixed 360px box cuts it — which is exactly the kind of claim the map was missing. 16 tests. The full suite runs 4709.
- Work map rows updated: the preview/confirm/bin row and the HiDPI row now name the new modules and say plainly what is still missing — the file-picker wiring, and a real desktop seen at 200%. Both stay partial (162 items: 55 done, 91 partial, 1 not started, 15 governance; open 92).
- A full scan of the map found no row that names a module which does not exist: the remaining partial rows are either work that needs the owner's machine (a real rollback on files, real systemd/dpkg/journal reads, a real gpg run, a real storage transport) or a real desktop to look at. That is recorded here so the next pass does not go looking for a missing module that is already there.

- P396: the reader asks through the policy instead of a bare dialog. `ReaderWindow.open_path` now reads the file's facts first (regular file, directory, symlink, device, or missing, with size, date and disk), shows the metadata line in the question, and after a yes turns that answer into a `drop_consent` grant that `preview_confirm.read` checks — so a symlink, a directory or a missing file is refused by the policy rather than by the reader's own error path, and nothing is read before the yes. A missing file now says it is missing instead of saying it is not a regular file. 13 tests in `tests/test_reader_consent.py` plus one added to `tests/test_preview_confirm.py`. Full suite 4723 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK.
- Work map row updated: the preview/confirm/bin row now names `reader_window.py` and says the delete half is still on the old `TrashWindow` path rather than `confirm_delete`, so the row stays partial (162 items: 55 done, 91 partial, 1 not started, 15 governance; open 92).

- P398: the bin asks through the policy before it takes anything. `TrashWindow.feed` reads the file's facts, shows the recoverable window in the question, and after a yes turns the answer into a `drop_consent` grant that `preview_confirm.confirm_delete` checks — so a directory, a symlink, a missing file, a file already in the bin or one on another disk is refused before anything moves, and the window says why. The move itself is still `trash.move`, the reversible bin that can restore. A missing file is now named missing on the delete question too. 7 tests in `tests/test_trash_consent.py` plus one added to `tests/test_preview_confirm.py`. Full suite 4731 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK.
- Work map row updated: the preview/confirm/bin row moved from partial to done, with the caveat in the row itself — the path is tested offscreen in Qt, not in a real desktop session (162 items: 56 done, 90 partial, 1 not started, 15 governance; open 91).

- P400: the error panel is a window now. `error_window.py` draws exactly what `error_panel` decided — a title, the headline, one block per section, one button per entry and the size from the data — and it invents no text. The two buttons that touch the outside world are injected: copying goes to a clipboard the caller passes, opening the folder goes to a launcher the caller passes, and a button the panel did not ask for is refused. 15 tests. Full suite 4746 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK. Rendered offscreen for a missing-DLL error and looked at: 560x528, Arabic right-to-left, the three blocks and the three buttons in place, nothing cut.
- Work map row updated: the error-explanation row moved from partial to done, with the caveat in the row — drawn offscreen, not in a real desktop session (162 items: 57 done, 89 partial, 1 not started, 15 governance; open 90).

- P402: the mirroring rules applied instead of described. `rtl_window.py` turns a real table around — each column moves with its header, so no value ends up under the wrong name — keeps numbers, paths, versions and digests left-aligned using the same test `rtl_apply` uses, turns back to the original order when applied twice, and puts a row of buttons in reading order without losing one. 16 tests. Full suite 4762 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK.
- Work map row updated: the RTL row moved from partial to done — the rules are applied to real widgets and the error window was seen in Arabic offscreen — with the caveat in the row that a real desktop session has not happened (162 items: 58 done, 88 partial, 1 not started, 15 governance; open 89).

- P404: the window gets the largest scale it can actually take. `window_scale.py` asks `hidpi_fit` which of 100/150/200 fits this screen with the window measured, then applies that scale to the font from the size the window started with — remembered on the window, so changing screens twice cannot compound into a huge font. A window that does not fit even at 100 percent keeps 100 percent and says how much it overflows instead of shrinking text into something unreadable. 13 tests. Full suite 4775 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK.
- A real bug found and fixed: `window_measure.report` measured the window at the requested scale and then `hidpi_fit` multiplied by that scale again, so a size was scaled twice. The measurement now happens once at 100 percent and `hidpi_fit` does the scaling, and the new test pins the relation `needed == hidpi_fit.needed(measure at 100, scale)`.
- Work map row updated: the HiDPI row moved from partial to done — measured and applied to a real widget — with the caveat in the row that the sizes are injected in tests and no real screen has been used (162 items: 59 done, 87 partial, 1 not started, 15 governance; open 88).

- P406: a template can be looked at before it is chosen. `theme_preview.py` draws one of the hundred as a small page from the catalogue's own entry — the background, the accent bar, the title in the template's text colour, right aligned, and block placeholders at the density the template promises, square for a sharp corner and rounder for a round one. Every colour comes from the entry, so a preview cannot promise a page the template would not produce, and it draws only: nothing is stored or applied. 16 tests, plus two previews rendered offscreen and looked at. Full suite 4791 passed (the same two Python 3.11-only failures).
- Work map row updated: the hundred-templates row moved from partial to done, with the caveat in the row that the preview is not wired into the customisation editor and no real desktop has been used (162 items: 60 done, 86 partial, 1 not started, 15 governance; open 87).

- P409: who owns each setting, as data. `settings_scope.py` puts every key the preferences know into one of three scopes — the owner's own taste, a machine setting that needs his word and an administrator, or a VM profile — refuses a key it does not know instead of guessing, answers whether the settings window may write a key by itself and why, lists the keys it would have to hand to the owner, and audits for any key left without a scope. 15 tests. Full suite 4806 passed (the same two Python 3.11-only failures).
- Work map row updated: the unified-settings row now names the scope module and says plainly that `settings.py` still saves everything into the owner's preferences, so the row stays partial (162 items: 60 done, 86 partial, 1 not started, 15 governance; open 87).

- P411: the settings window saves through the scope. `Settings.apply` now builds its changes and divides them with `settings_scope.split`: the owner's own keys are saved, and a machine or VM setting becomes a line in the status bar saying it needs his word instead of being written. One classification corrected while wiring it: the interface language is the owner's own session, so it moved to his scope, and the machine scope is now the install modes and the default file manager — which already had its own confirmation path, left as it was. 24 tests across the two files. Full suite 4813 passed (the same two Python 3.11-only failures), `tests/qt_smoke.py` 80 tests OK.
- Work map row updated: the unified-settings row moved from partial to done, with the caveat in the row that the hand-over is a message rather than a real privilege path and no desktop session has been used (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).

- P413: what a download may do next. `download_gate.py` classifies a file from its extension and answers one of four things — open, ask, send to the scanner, refuse. An executable, a script or an archive never opens by itself: without a verdict it goes to the scanner, a bad verdict is refused, and a good verdict still asks the owner, because a scan is evidence and not permission. Documents, images and media open by the owner's choice, and an unknown kind is asked about rather than guessed. 22 tests. Full suite 4835 passed (the same two Python 3.11-only failures).
- Work map row updated: the default-browser row now names the gate and says the browser itself is still not configured and the gate is not wired into a download path, so the row stays partial (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P415: the path a download takes. `download_flow.py` records a download with its source and size, asks the gate what the file is, takes the scanner's verdict when one arrives, and records the owner's answer. Each state has one way out: a record waiting for a scan does not take an answer, and a record waiting for the owner does not take a verdict. No source means refused before anything else is asked, over 4 GiB is a question rather than a quiet yes, and a good scan still does not open an executable by itself. 28 tests. Full suite 4865 passed (the same two Python 3.11-only failures).
- P416: the download panel. `download_panel.py` turns a flow record into one panel: a title, a state line, a size line, and the buttons the owner may press now. The open button appears only for an allowed record, and while the owner is being asked the default button is refuse, so a file opens only when he presses open himself. 26 tests. Full suite 4891 passed (the same two Python 3.11-only failures).
- Work map row updated: the default-browser row now names `download_gate.py`, `download_flow.py` and `download_panel.py`, and says plainly what is still missing — no default browser is configured, no window is wired to the panel, and no real download has been scanned and opened. The row stays partial (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P418: what a button press does. `download_actions.py` is the other direction of the panel: a press comes in and the record moves the way that button says, or the press is refused because the panel never offered it. A stray press from a stale window cannot open a file the panel did not offer, asking for a scan scans nothing and leaves the download waiting, and refusing an allowed file is the owner changing his mind, so it goes to refused and cannot open again. 22 tests. Full suite 4913 passed (the same two Python 3.11-only failures).
- P419: the arrangement of two screens. `display_layout.py` holds more than one screen as data: where each sits, which is primary, whether two overlap, what the whole desktop measures, which screen holds a point, whether HDR may be on, and whether a window stays on one screen. Exactly one primary, overlap refused by name, gaps reported with both names, and HDR only when every screen has it. 27 tests. Full suite 4940 passed (the same two Python 3.11-only failures).
- Work map rows updated: the default-browser row now names `download_actions.py` as well, and the multi-screen row names `display_layout.py` and says the hardware read and the window wiring are still missing. Both rows stay partial (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P421: the download record. `download_history.py` keeps a bounded local list of downloads: a name, the site it came from, its size, what the record said, and when. Only the site is kept, never the full address, because a download link can carry a token in its query and a history that keeps it leaks it. A row needs a name, a site and a time; the list is bounded, and clearing keeps the newest rows so it can never be emptied by accident. 30 tests. Full suite 4970 passed (the same two Python 3.11-only failures).
- P422: the exact version that was reviewed. `exe_version.py` compares the version a file reports with the version that was reviewed. Only the same version passes: a newer one is a different program nobody reviewed, so it is refused with both numbers named; a file that will not say its version has not been identified, so missing is a refusal; and comparison is on numbers, not text, so 1.4 equals 1.4.0.0 and 1.10 is newer than 1.9. 24 tests. Full suite 4994 passed (the same two Python 3.11-only failures).
- Work map rows updated: the default-browser row now names `download_history.py`, and the Wine/VM review row now names `exe_scan.py`, `prelaunch_check.py` and `exe_version.py` and says the version-resource read and a real review window are still missing. Both rows stay partial (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P424: the eight-hour accessibility sweep. `a11y_sweep.py` plans the night before it runs: seven phases (keyboard, names, contrast, RTL, scale, dialogs, forms) adding up to 480 minutes, each with when it starts and ends and what it checks. A budget too small is refused with the shortfall named and the phases are not quietly shortened, and coverage counts from the phases themselves. 23 tests. Full suite 5017 passed (the same two Python 3.11-only failures).
- P425: whether a guest snapshot fits. `vm_snapshot_space.py` answers before the snapshot is taken: does it fit with the 32 GiB host reserve, and if not, which older snapshots could go. The newest verified snapshot is never a prune candidate because it is the way back, an unverified one goes first since it restores nothing, and a hopeless case is a refusal with the shortfall named. 24 tests. Full suite 5041 passed (the same two Python 3.11-only failures).
- Work map rows updated: the eight-hour accessibility row now names `a11y_sweep.py` and says no real eight-hour run has happened on a machine, and the guest-snapshot row now names `vm_snapshot_space.py` and says no real disk read, snapshot or restore has happened. Both rows stay partial (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P427: what the mascot may notice. `observation_guard.py` draws the line: cursor position, window rectangle, media playing state and idle seconds are allowed; screenshots, window titles, clipboard, typed text, file contents and audio are refused by name, with no setting that turns them on. An allowed kind carries only its declared fields, so a cursor observation arriving with a `text` field is refused rather than quietly trimmed. 26 tests. Full suite 5067 passed (the same two Python 3.11-only failures).
- P428: when the mascot stops. `mascot_pause.py` decides the pause from its signals and says what a pause does and does not stop. The owner's own pause wins and only he lifts it; a game, a fullscreen window, an incognito window or a focus session pauses it by itself with the reason named; incognito also stops the observations; and the security side keeps running, because paused must not read as unprotected. 26 tests. Full suite 5093 passed (the same two Python 3.11-only failures).
- Work map rows updated: the mascot motion row now names `observation_guard.py` as the limit on what may be noticed, and the game/incognito row names `mascot_pause.py`. Both say the real desktop and process reads are still missing, and both rows stay partial (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P431: one reserve, one snapshot limit. `vm_snapshot_space.py` (P425) asked the same question as the older `vm_snapshot_budget.py` with different numbers — its own 32 GiB reserve and no snapshot-count limit against the budget's 20 GiB and four-snapshot limit. The reserve and the limit now come from the budget module, a guest at the limit is refused with the numbers named, and what stays new is the prune order. 30 tests. Full suite 5119 passed (the same two Python 3.11-only failures).
- P432: one owner for the pause. On the owner's decision, `pause_rules.py` now owns the whole pause decision — the owner's own pause, a game, a fullscreen window, an incognito window and a focus session — and `mascot_pause.py` reads that answer back and renders the Arabic line instead of deciding anything. The cases that used to disagree (fullscreen, focus, manual, manual plus a game) are pinned in `UnifiedWithPauseRulesTests` with their before and after. 66 tests across the two files. Full suite 5128 passed (the same two Python 3.11-only failures).
- Standing rule recorded from the owner (1:05 PM): one question, one owner. Two modules that answer the same question with different numbers or rules is a defect, not a style choice; a module that answers a question another module already owns must read it back instead of deciding again. Work map rows for the guest snapshot and the mascot pause now name the owner module first (162 items: 61 done, 85 partial, 1 not started, 15 governance; open 86).
- P435: the owner register. `docs/OWNERS.md` records the owner's rule from 1 January (one question, one owner) and lists the questions that were checked by reading the code, with the module that owns each one and the modules that read its answer instead of deciding again. It also records the four work-map rows that were checked and found to be duplicates of an existing owner, so nobody builds them a second time. The file grows as rows are reviewed; a question that is not in it has not been reviewed yet, which is not the same as having no owner.
- P435: the owner register and the one light read. `docs/OWNERS.md` records the owner's rule from 1 January (one question, one owner), the questions checked by reading the code with the module that owns each one, and the four work-map rows that were checked and found to be duplicates of an existing owner so nobody builds them twice. `docs/NEEDS-DEVICE.md` now carries one copy-paste block of read-only commands (failed services, broken packages, last boot, disk, block devices, and a gpg verify when a signed manifest is present) that covers three of the device rows in a single output file, and marks the eight rows that need real hardware or a real action as not being asked of the owner now. Rule recorded: no new module unless a question genuinely has no owner — extending an existing owner is not a defect, duplicating one is.
- P436: the program card. `program_status.py` keeps its four-state answer and gains `card()`: one line per field with a source beside every one — `package` from dpkg, `state` from the module that decided it, `source` naming where the answer came from (dpkg for installed, apt metadata for available or not installed). A value that arrives without a source is refused, because a value with no source is a guess wearing a value's clothes; a field nobody can answer is written as unknown with its reason rather than filled with an invented version or signature; a program with an unknown state is refused rather than given a source it does not have. 23 tests. Full suite 5177 passed (the same two Python 3.11-only failures).
- Work map: the programs row now names `program_status.card()`, and one row was added from the owner's note — the interface labels stay in the running language until a restart, recorded as a deliberate behaviour and not fixed now (163 items: 61 done, 86 partial, 1 not started, 15 governance; open 87).
- P438: one route per program. `launch_plan.py` gains `route_key`/`route_for`/`assert_distinct` and a `Route` type: a program has one route, spelling is normalised with `os.path.normpath`, and case is folded with `os.path.normcase` — deliberately, because on Linux `a.exe` and `A.exe` are two different files, so two routes for them are refused by name instead of being merged. 13 tests.
- P439: finding a screen or a command by name. `command_palette.py` folds the letters people actually type (أ/إ/آ to ا، ى to ي، ة to ه) and drops the diacritics before comparing, indexes entries with unique ids, searches by label and keywords, and answers `decide` with run or ask — a dangerous kind is always a question, never an execution. `command_palette_ui.py` is the dialog: typing filters, arrows move, Enter records the choice, and it runs nothing itself. 17 tests.
- P440: the home page as cards. `home_cards.py` holds each card as data: title, value, the module that owns the value, and what to do when that module cannot answer — a card whose source is unknown says so instead of inventing a number, and `attention` collects the ones worth a look into one line. `home_cards_ui.py` draws them. 11 tests.
- P441: the window's own chrome. `app_chrome.py` answers geometry and text only (title line, bar height that keeps a usable share of a short window, drag offset, cover fit without stretching); `app_chrome_ui.py` draws it: a frameless window, a wallpaper layer, a title bar with a drag, and three window buttons. 15 tests.
- P442: the shell that puts them together. `shell_actions.py` owns the one rule a choice takes — a dangerous entry returns ask until it is confirmed, and nothing runs on an ask; `hub_shell.py` builds the window from the cards, the palette and that rule, reads the status line from `system_status` and the program card from `program_status` rather than computing either again, and opens the palette on Ctrl+K. 8 tests. Checked in the running window: 22 palette entries, 4 cards, and asking for disk formatting returns ask with nothing run, then run with the honest answer that no disk is selected and nothing was written.
- P443: the three defects the owner could see. `home_cards.columns_for` and a width-driven re-layout in `CardsPanel` (equal columns, a minimum card width, RTL kept); `GlyphButton` draws minimise, maximise and close itself with a hover and a pressed tint, so no window button is an empty box; `app_chrome.clock_text` plus a 20-second timer, so the clock is read again instead of being remembered from build time. The clock was measured against the machine: 16:06:48 showed 4:06 م and 65 seconds later 16:07:53 showed 4:07 م. The bar uses Latin digits because the Arabic-Indic five (٥) at 14 px reads as a zero (٠), and a clock nobody can read is worse than a Latin one. 60 tests across the four suites.
- P444: the hub opens the shell window. `hub.window_factory()` returns `hub_shell.Shell` and `main()` shows what `build_window()` builds; the import stays inside the call because `hub_shell` reads `APPS` from `hub` while it loads. The old `Hub` body is untouched and still exercised by `tests/qt_smoke.py` (80 tests). 5 tests.
- P445: the glass layer and the floating bar. `app_chrome.GLASS` owns every alpha in one place and `glass_qss(theme)` turns them into the stylesheet, with `hex_rgba` bringing the theme's accent into it; the window is `WA_TranslucentBackground` over a rounded backdrop, the cards are dark glass with a shadow and a light edge, the palette is glass with the theme's selection colour, and the full-width strip is gone. `task_bar.py` words the pills and `task_bar_ui.py` draws them: a floating capsule centred at the bottom, a ring per pill that takes the tone of the reading, a caption that says what the number is (فاضي / مستخدم), a mark on the pill that opened the card, and a card centred on its pill with an arrow, kept inside the window. Readings come from `system_status` — `/proc/meminfo`, `/proc/stat` twice, `shutil.disk_usage` — and are read again every two seconds; `psutil` is not in `config/package-lists/rawya.list.chroot`, so no new dependency was added. The processor reading was checked against real load: 2% idle, 100% under load, 0% after. 24 tests for the bar and 16 for the glass.
- Work map rows updated: the Workspace row now names the cards, the palette, the shell actions, the chrome and `hub_shell.Shell`, and says the bar buttons still open the old hub pages and nothing has run from the search yet. One row was added for the floating bar and stays partial: the numbers are memory, processor and disk only, no other program's windows are on the bar, and no real KDE session has been seen (164 items: 61 done, 87 partial, 1 not started, 15 governance; open 88).

- P447: the network, the disk and the backlight. `system_status` gains `network_bytes`/`network_rate` from `/proc/net/dev`, `disk_sectors`/`disk_rate` from `/proc/diskstats` with loop and ram devices skipped, and `brightness_percent`/`brightness` from `/sys/class/backlight`. A backlight level above its own reported maximum is refused rather than clamped, because a number that cannot be true is not a reading. 11 tests (9 new). No new package: every reading is a `/proc` or `/sys` file.
- P448: the programs using the machine. `process_list.py` reads `/proc` itself: `parse_stat` takes the name from the first `(` to the last `)` so a name with spaces or brackets survives, `parse_status` reads `VmRSS`, `cpu_share` compares two readings, `snapshot(proc)` returns the rows, `top(rows, key, count)` orders them, and `describe` words one row. `psutil` is not in the ISO package list, so nothing was added for it. 12 tests.
- P449: off means off. `service_state.py`: a switch reads off only for `inactive`, `failed` or `not-found`, and on only for `active`; every state in between (activating, deactivating, reloading, an empty answer) is unknown rather than off. `all_off` answers None when any switch is unknown, so one unknown cannot be averaged into a yes. 14 tests.
- P450: what is playing. `media_state.py`: `state_from` (playing, paused, stopped, anything else unknown), `parse_metadata` over the three lines the player is asked for (status, artist, title), `progress(position_us, length_us)` that refuses a zero or negative length instead of dividing by it, and `describe` for the bar line. A player that says nothing is unknown, not stopped. 12 tests.
- P451: the radios. `radio_state.py`: `parse_rfkill` (index, name, soft and hard block), `radio_off` (off only when the machine says blocked, in software or hardware), `all_off` (one unknown makes the answer unknown), `parse_nmcli_radio` (enabled, disabled, unknown per radio) and `describe`. 17 tests.
- P452: network, battery and brightness on the bar (superseded). PR #312 was closed with a comment and its branch left as it was: the capsules were still sized by the layout, so three of them clipped their units. Nothing from it was merged.
- P453: capsules that fit, arrows, and a rule for too many. `PillWidget` measures its own text with `QFontMetrics` and sets a fixed width, so a capsule can never be narrower than what is written in it; the network capsule carries `↓` and `↑` so download and upload cannot be confused. `task_bar.fit` and `BarRow.trim` keep the three core capsules and drop the rest from the end, showing `+N` for the hidden ones, and `FloatingBar.set_room` gives the bar the window's room so the bar takes only what it needs. 30 tests.
- P454: what a notification looks like on the bar. `notification_plan.py`: `Notification` (app, summary, body, urgency, replaces_id, actions, all validated), `line` (app then summary, cut with a mark rather than dropped), `tone` from the urgency, `keep` (newest first, one per app and summary, bounded), `may_interrupt` (critical only, never during quiet) and `replaces`. It does not claim the D-Bus name; it answers what the bar shows. 16 tests.
- P455: taking the notification name, and giving it back. `notification_owner.py`: `owner_of` (an empty answer means nobody owns the name), `take_plan` (free means take, ours means keep, another owner means ask unless replacing was allowed), and `exit_plan`/`restart_plan` (a name still ours after a crash is reported, never silently kept). Nothing here touches Plasma's service: it is the decision and the way back. 16 tests. The question of whether Abu Rawya should be the notification daemon at all is with the owner.
- P456: the ring and the colour answer the same question. The owner's rule — a ring and a colour must not answer two different questions — is now code: `task_bar.LIMITS` holds one pair of limits per kind and `tone_of(kind, used_percent)` is the only way a tone is decided. Memory and processor are green under 70% used, orange to 85%, red above; the disk gets its own limits, green under 80%, orange to 90%, red above; the battery is judged by the share gone (100 minus what is left). `memory_pill`, `cpu_pill` and `disk_pill` all ask it, so a machine with 16% of its memory used and 1.6 GB free is drawn as healthy and a disk at 97% is drawn as the one that needs attention. `task_bar_ui` gives every capsule its name before the number, measures itself from the resolved fonts, widens itself in `showEvent` when its text is bigger, and hides a removed capsule at once so it cannot paint over the row. 35 tests. Checked by eye on the real bar and on a drawn bar with three states.
- Work map rows updated: the floating-bar row now names the network, battery and brightness readings, the per-kind limits and the capsule rule, and still says what is missing (no graphics card, no temperature, no other program's windows, no real KDE session). The monitoring row moved from done to partial, because GPU and temperature are not read anywhere and the battery and backlight have no device here, so half of that row's list is not answered yet. Totals: 164 items (60 done, 88 partial, 1 not started, 15 governance; open 89).
- Local full suite after P456: 5,389 tests, zero failures, and the same two import errors that predate this work (`test_firmware` and `test_windows_boot_media` name modules — `firmware_boot`, `windows_boot_media` — that are not in the tree).

- P458: what the hardware panel says about a driver. `hardware_panel.py` reads `driver_inventory`'s records and answers one of three things per device — covered (the kernel says a driver is in use), kernel_module (nothing bound but the kernel lists a module, so the driver exists and is not bound: a question, never an automatic load), no_driver (nothing bound and no module listed, so the panel says it does not know rather than claiming a package is missing, because a driver built into the kernel would still show as in use). `rows`, `counts`, `summary_line` and `kernel_note` say once that most Linux drivers are in the kernel. 14 tests.
- P459: the PCI devices from the kernel's own files. The owner's decision, through main: read `/sys/bus/pci/devices` and do not add `pciutils` to the ISO, because the ISO is part of the product and `/sys` holds the same information. `pci_sysfs.py` reads vendor, device, class and the `driver` link of every device directory into the same record shape `driver_inventory` produces, so the reading and the verdict never end up with two owners. A small vendor table (44 ids) and a class table by the kernel's class code; `label` names a device only from what it knows — "Intel — كرت شاشة" when both are known, "الشركة معروفة، الفئة مش معروفة" when half is, "الشركة والفئة مش معروفين" when neither — and an id that is not in the table never gets a nearby name. 17 tests.
- P460: the panel that arranges names and verdicts. `hardware_view.py` owns none of the three questions: the name comes from `pci_sysfs.label`, the verdict from `hardware_panel.verdict_for`, the words from `hardware_panel.reason_for`. It arranges them into one line per device, the rows in slot order, the ones that are not covered, and a panel with a title, one summary line, the kernel note and the counts. `screen(root)` answers with the panel or with "مفيش أجهزة مقروءة من <path>". The Arabic in `summary_line` now agrees in number. 10 tests.
- P461: the hardware panel as a window. `hardware_panel_ui.py` draws one device per line with a dot on the leading edge (green covered, amber a module that is not bound, red nothing bound and nothing listed), the summary, "محتاج نظرة" (or "مفيش حاجة محتاجة نظرة"), and the kernel note; `build(panel, theme)` wears the same glass as the rest of the shell. There is no button anywhere, and a test asserts the panel holds no `QPushButton` at all: a reading does not act. 9 tests. The first run failed in the two source-only review jobs because that environment has no PyQt6; the guard the other Qt tests use fixed it and the re-run was green.
- P462: the hardware page inside the shell. `page:hardware` joins the palette's pages, `show_hardware()` swaps the body for the panel, `show_cards()` goes back, and a refresh rebuilds whichever page is showing. Two defects were found by looking at the real window rather than at a test: the replaced page kept painting under the new one, because a removed widget is not hidden until it is deleted, and a machine with more devices than the window cut the last ones off, so the page scrolls. 6 tests. Seen in the running shell window: 11 devices, the unbound Intel host bridge first under "محتاج نظرة".
- Work map row updated: the PCI inventory row now names `pci_sysfs.py`, `hardware_panel.py`, `hardware_view.py` and `hardware_panel_ui.py`, says the reading is `/sys` and needs no package, and says plainly what is still missing — the USB side, no real ISO desktop session, and nothing that loads, installs or removes a driver by design. Totals unchanged: 164 items (60 done, 88 partial, 1 not started, 15 governance; open 89).
- Local full suite after P462: 5,445 tests, zero failures, and the same two import errors that predate this work (`test_firmware` and `test_windows_boot_media` name modules that are not in the tree).
- P463: the window frame and the scrollbar are ours. The owner's complaint about the look was about the frame, not the screens: the title bar was a pale 16-alpha strip that read as the desktop's own bar, and every scrollbar was the desktop's grey trough with arrows. `GLASS["title_bar"]` is the dark tint now, the bar carries the theme's accent line under it with its own label colours, the window buttons have a rounded hover, and `glass_qss` styles vertical and horizontal scrollbars as a thin translucent handle on no track with no arrows. 4 tests in `test_glass`. A note for whoever sends screenshots: a grab of a frameless translucent window has no desktop behind it, so the transparent margin comes out grey and the frame looks native; composite the grab over a wallpaper before judging it.
- P464: the USB devices from the kernel's own files. `usb_sysfs.py` reads `/sys/bus/usb/devices` instead of adding `usbutils` to the ISO: device directories only (`1-1`, `2-3.4`; an interface `1-1:1.0` is a part of a device, not a device), `idVendor`, `idProduct`, `bDeviceClass`, the interface's `driver` link, and the device's own `product` and `manufacturer` strings. The naming rule is the PCI rule with one addition: the product string the device reports about itself is evidence, so it is used first, then the vendor and class tables, and whatever is unknown is written as unknown. 15 tests.
- Work map rows updated: the PCI inventory row now also names `usb_sysfs.py` and says the USB side is read from `/sys` with no package; the Workspace row now says the floating bar, the hardware page and the window frame are all drawn by the shell, and that no real desktop session has been seen. Totals unchanged: 164 items (60 done, 88 partial, 1 not started, 15 governance; open 89).
- Local full suite after P464: 5,464 tests, zero failures, and the same two import errors that predate this work.

- P486: the settings page. `settings_view.py` owns nothing it does not also read: the language comes from `language_choice`, the theme from `themes`, the glass level from `glass_budget`, the frame rate from `repaint_gate`, and the rest from `preferences`, and `save` returns only what really changed. `settings_ui.py` draws it with a row per field and a path field that elides in the middle with the whole path in the tooltip. `hub_shell.show_settings` applies the theme, the glass layers and the frame rate live, and the window's title follows the page it is showing. 18 tests.
- P486b: the bar's three defects. The Arabic capsule lost every number because `PillWidget` added its value label only in the English branch; the capsule's width now comes from the fonts actually in it (`_needed` over `fontMetrics().boundingRect`) and is measured again once it is in the row, so a unit cannot be cut off; `task_bar.percent` writes the sign the language writes, and `task_bar.unknown()` replaced the hardcoded Arabic word. The storage path is shown whole in both languages.
- P488: the health page. `health_view.Sampler` reads `system_status` — the module the bar reads, not a second source — with the processor taken as a delta between two moments; `History` keeps only what the page itself sampled while it was open. Every percentage is written with its word ("19% used"), the four rows share one shape (name on the leading edge, reading on the trailing one), and the chart is drawn against the range the samples really covered with both ends of the axis named and the last point's value written beside it. 41 tests.
- P489: the activity log. `activity_log.py` reads `audit_log` — the append-only, hash-chained trail — newest first, and puts the chain's verdict above the entries. Action names and detail keys are Arabic in the Arabic page, a name nobody wrote a word for is shown as recorded, recorded values are isolated LTR so a path is not reordered, and the time is the local clock with the raw stamp in the tooltip. 30 tests.
- P490: every package rebuilt as a diff on the current `origin/main`. Whole-file packages built from an older base were overwriting the merge agent's work in `task_bar.py`, `task_bar_ui.py`, `app_chrome.py`, `app_chrome_ui.py`, `hub_shell.py`, `preferences.py` and `tests/test_task_bar.py`; a green suite was not proof. The three-way merge (base `b48e5a8`, ours `origin/main`, theirs mine) left six conflict hunks, every one in a place where main's side was empty, and the checklist of what main added and how it was proved to survive is in `p490-merge-checklist.md`.
- P492: the backups page. `backup_view.py` writes a real `.tar.gz` and a record made by `snapshot_verify`, reports the path, the size and the SHA-256, refuses to overwrite a backup or to take a name that is a path, and answers for the file on disk afterwards: ok, missing, changed, or a record edited after the fact. `backup_ui.py` draws it with a name on each row, the verdict stated rather than implied, and one button that says what it wrote or why it failed. 27 tests.
- Local full suite after P492: 5,780 tests, zero failures, on a fresh worktree at `origin/main` (`97b4f40`) with the package applied.
- P498: the first start, and the page handle on the card. `first_boot_state` keeps the record beside the program's own files, written to `.new` and `os.replace`d, and stores no password; `first_boot_gate` answers `needs_setup()`/`start()`/`finish()`/`window_for()`; `first_boot_window` and `first_boot_ui` draw one question at a time on a 620-760 px card, in a 680 px column, Arabic RTL or English, with no password field; `hub.main()` asks the gate before it opens the hub. The scroll bar defect from P497b is closed: the native bar painted its slot from the palette, and that slot fell in the strip beside the card where it read as a groove, so the bar is hidden and `_ScrollHandle` draws the handle on the card instead, 6 px inside the edge, following `rangeChanged`/`valueChanged` and hidden when the page fits. Measured at 600 px: `bar max 374`, handle at x=24..33 (card starts at 18) in Arabic and 1302..1312 (card ends 1318) in English, y 102 -> 206 -> 309 at value 0/mid/max, pixel inside the handle (91,94,105) against the page's (11,18,33). The setup window scrolls on a short screen: card 308 at 760 px with no bar, `maximum = 88` at 300 px. 40 tests.
- P499: the review before a write. `install_review.build` asks `install_preflight`, `install_readiness` and `disk_write_guard` their own questions, keeps each answer whole, and answers `may_write` only when all three agree; `refused_by` names every owner that said no and nothing is summarised away. A request without a `/dev/...` device is refused rather than guessed. 10 tests.
- P500: the review screen. `install_review_ui` draws the device and the action, the profile and its package count, one section per owner holding that owner's own sentence, the verdict and a note that the screen writes nothing; the write button follows `review["may_write"]` and a refused review makes `write()` a no-op, and a disabled primary button is styled dimmer so it does not invite the click. `install_readiness.describe` gained an Arabic sentence with the count in its Arabic form. A doctored review in the tests proves the screen reads answers back instead of rewording them. 8 tests. Seen offscreen in Arabic: allowed and refused.
- P501: the installer's three steps. `install_flow` orders disk, profile and review, and each step is done only when its owner says so: a disk the inventory found and does not protect, a document `installer_profile_document` accepts, and a review that allows the write; the review is not built before its two answers exist. Owner names are joined with a و on the last one («التجهيز وحارس القرص قالوا لأ»). 11 tests.
- Local full suite after P501, with the project's own runner (`python3 -m unittest discover -s tests -p "test_*.py"`) on a fresh worktree at `origin/main` (`0673428`): 5,863 tests, OK. Two rules are now part of every package: a test is a method inside a `unittest.TestCase` (unittest does not collect module-level `def test_...`, so those silently never run), and any file that touches PyQt6 is guarded so a runner without Qt skips instead of failing.
- P503: the installer window. `install_window.py` draws the flow's three steps with where each one stands, the open step's body, the flow's line and Cancel + Write; it answers nothing itself (a disk is a callback with its path, a profile a callback with its key, and `write()` fires only when the flow is finished). A protected disk is shown with its reason and no button. The review screen is embedded with its own two buttons hidden, because two «اكتب» buttons on the write screen is one too many. Two defects main found in the images were fixed in the same patch: `install_flow` was putting `str(ValueError)` on screen (now `_missing_parts()` names what is missing in Arabic), and a step could be marked done before the step before it (now a prefix rule: a step is done only when every earlier step is done). 10 tests.
- P504: the setup runs at login. The image closes KDE's welcome and starts the Abo Rawya desktop, but nothing started the setup, so a fresh image landed on a desktop that never introduced itself. `first_boot_launch.py` answers `plan()` (ask/quiet, one Arabic line) and `main()` opens the window only while the record says the machine still owes a first start; `etc/xdg/autostart/abo-rawya-first-boot.desktop` runs it hidden, after the panel. A start that stops half way keeps what it got. 4 tests, and the login path was run for real to take the film's first-boot scene.
- P505: the payload check follows the installer. `scripts/verify_live_payload.py`'s `CRITICAL` list is what the ISO build proves byte-for-byte against the tree, and it named none of this phase's files, so an image missing them would have passed. Added the six `first_boot_*` modules, the autostart entry and the four installer modules. Three tests: every demanded path exists in the tree, the first-start and installer files are in the list, and the list has no duplicates.
- Correction to P502's docs: `first_boot_state.state_path()` is `$XDG_CONFIG_HOME/abo-rawya/first-boot.json` (default `~/.config/abo-rawya/`), not "beside the program's own files". On a live session the home is per-session, so every live boot asks again — correct behaviour, not a defect; an installed system keeps the record.
- Local full suite after P505, with the project's own runner on a fresh worktree at `origin/main` (`0761d7a`): 5,882 tests, OK.
- P508: the update that never finished is settled before the setup asks anything. `interrupted_update` writes a small marker before the swap and clears it after; `update_at_start` is the one place the login reads it: no marker, or an update that finished, means the start goes on exactly as before (a stale marker is cleared, and a marker that will not clear is not worth a login), an unfinished update with a matching snapshot shows the owner the two choices, and an unreadable marker, a version from neither side of the marker, a running version nobody wrote down, or a snapshot that does not match all come back as «needs the owner» and roll nothing back. The check runs first, before any setup question, and a check that raises becomes that same answer instead of a dead login; `update_decision_window` draws it with one button that only closes. The running version is read from `ABO_RAWYA_VERSION` and an unknown version asks rather than assumes. 20 tests. Still open on the row: the writer of the marker (`interrupted_update.begin`) has no caller yet, because the update path that would call it is not wired (row 215), so on a real machine the check answers quiet.
- Local full suite after P508: 5,913 tests, OK, on `46b23ae` with the package applied.
- P509: the decision window takes the decision. P508's window named two choices and offered one button that closed, which is a dead end. `update_decision.py` now records the owner's answer in `update-decision.json` beside the marker, tied to that exact update (from, to and start time), written `.new` + `os.replace`; `update_at_start.check` reads it first and, when it matches the marker, clears both and lets the login go on instead of asking the same question at every start. The window's deciding button is «إكمال بالنسخة اللي على الجهاز» and it writes that answer; «سيبها زي ما هي» decides nothing and only closes; the rollback is not a button at all, because the path that would carry it out is not wired, and the window says exactly that. 11 new tests (31 with P508's). Matrix row 72 is back to «جزئي» with the missing piece named: `interrupted_update.begin` still has no caller, so nothing writes the marker on a real machine yet.
- P510: the update runs. `update_run.py` is the executor the whole chain was waiting for: it refuses anything that is not an allowed plan with a recorded snapshot, checks every staged file against its manifest digest before the first file moves, writes the interrupted-update marker before the swap and clears it only after the update is done, keeps the file it replaces under `old/<stamp>/` (nothing is deleted) and puts those kept files back when the post-check fails, leaving the marker for the next start to report. `scripts/apply_update.py` is the real path: the owner runs it, `update_transaction` says whether the update may start, `self_update_gate` whether his word names the version, and only then does a file move. 13 tests, two of them through the command line: a word that does not name the version exits 3 with nothing touched, and the right word finishes the update and keeps the old file. Matrix row 215 stays «جزئي»: there is no screen yet, no real update has been run on a device, and the manifest signature is the release path's (row 214).
- P511: the update screen in the hub. `update_run` now reports each phase through an optional `on_step` callback, so a screen shows what the executor did rather than what it expected; `update_page.py` answers as data (the six steps of `update_transaction.steps` with their state, the verdict, and the refusal in the words of the module that refused); `update_ui.py` draws it with a state badge per step (تم/جاري/مستني/فشل/مرفوض/مش محتاج, each with its own word and colour), the whole refusal line, a field for the owner's word and a run button that is dimmer and disabled until the plan and the word allow it. The page reads one drop folder (`~/.config/abo-rawya/update/`: manifest, snapshot, package) and says so plainly when nothing was dropped. Registered in `hub_shell.py` as `page:update` — the four places, and the file is mine until the parent says otherwise. 11 new tests (24 with P510's); four screenshots taken from the real builder: before, during (step 4 «جاري»), a refusal with its full sentence, and a post-check failure with step 5 «فشل» and step 6 «تم». Row 215 stays «جزئي»: no real update has run on a device yet.
- P512: the interface speaks one language at a time, and the update screen says a thing once. `file_manager_preview.py` now asks `localization` for every line (the toolbar, the places panel, the folder tiles), the Arabic the two `runtime_window` sentences were missing is in `localization.py` (12 keys added, none changed or removed), and `restore_view`'s Arabic side got the `summary_keep_one` key it never had. `scripts/ui_language_audit.py` reads the modules as text and reports four defects with file and line: a key the Arabic side never got, a literal handed to the bridge with no Arabic behind it, a widget built from an English literal, and a screen that never asks for a translation at all. 13 tests, and the audit is now a CI step: `test_ui_language.py` runs in `patch-checks`. Measured: 0 findings on the shipped tree, and 1 finding (file, line, words) when the same defect is planted. The update screen's refusal used to say the reason twice on one short window; now the line above the steps carries it and the step says only where it stopped.
- P513: the developer window reads the way the interface reads. `localize()` itself now asks `apply_direction` before translating, so the four modules that translated without setting a direction (`behavior_studio`, `developer_studio`, `file_manager_preview`, `playground`) are covered in one place; measured on a real widget: English → LTR, Arabic → RTL, Arabic twice → RTL (no flip-flop), back to English → LTR. `developer_studio`'s purpose column and "External optional" are Arabic, `C++`/`g++` are isolated so they do not render as `++C`/`+g` in an Arabic row, the last row is not half hidden, and the table headers and cells are checked by `ui_language_audit` now that it reads `setHorizontalHeaderLabels` and `QTableWidgetItem` (a planted English table header produces five findings with file and line; the shipped tree produces none). 12 tests.

## مدخلات المنفّذ (أرقام `p5xx` ملكي وحدي)
المدخلات دي بُنيت على `4cb393f`، وكل مدخل مكتوب بأثر رجعي وبيقول الكوميت اللي دخل بيه.
أي إضافة جديدة تتحط هنا في الآخر، ومفيش مدخل بيتشال أو بيتعاد كتابته.

- **٢ يناير ٢٠٢٧ · دخل في `ddef34a`** — P514: the storage preflight reads as a screen, not as numbers. Five defects main found in the images, all fixed: the alternating rows were painted as white blocks because the theme defines no alternate-row colour (the row colour now comes from the theme), `/dev/nvme0n1` was drawn `dev/nvme0n1/` (the device column is isolated the way the mount points already were), the raw capacity read as a twelve-digit number that looked like a date and now reads `512.1 GB`, the threshold sentence was a mistranslation and the two columns that repeated the same fallback line are separate, and the last row was half hidden under the buttons. 12 storage tests; suite 5,984.
- **٢ يناير ٢٠٢٧ · دخل في `e5fd89a`** — P515: Qt's own words speak the interface language. `qt_texts.py` finds the Arabic `.qm` set and installs a `QTranslator` in `hub.main()` and `first_boot_launch.main()`, so every standard button, every `QFileDialog` word and the text-field menu follow the language; a build with no translations changes nothing, and `settings.py` installs it again when the language changes. The audit gained `hand_written_standard_text` — an "OK"/"Cancel" typed onto a standard button puts back the English the translator just removed — and the shipped tree reports zero. Capacity is one unit (GiB) across the storage screen, with the three wording fixes. Suite 5,991.
- **٢ يناير ٢٠٢٧ · دخل في `3cb6539`** — P517: the five things main found in the dark file dialog. `Folder` became «مجلد» through the model's own icon provider, because Qt has no Arabic for that column at all (`translate("QFileSystemModel","Folder")` answers `Folder` in every language) and a row is typed once, so the provider goes in before the folder is read. The filter box's arrow is back as two small SVGs chosen by the theme's text brightness: the theme's sheet makes Qt draw a combo without its arrow, and three QSS border tricks drew a white box in this style. The date column has room, the sidebar has 150 px so «الحاسوب» and `sandbox` are whole, and the two dictionary translations are natural Arabic («اعثر في:» → «المكان:», Qt's «الأدّلة» → «المجلدات» — an item of the filter combo, not a label). Suite 6,001.
- **٢ يناير ٢٠٢٧ · دخل في `3cb6539`** — P518: the words and their arrows are in the payload. `scripts/verify_live_payload.py`'s `CRITICAL` list named neither `qt_texts.py`, `localization.py` nor the two arrow SVGs, so an ISO built without them would have shipped an arrowless combo and English type names and passed every check. The hub's own imports (`a11y`, `navlog`, `themes`, `theme_store`, `preferences`, `favorites`, `settings_view`) went in with them, because the import-following test refuses a tree where a listed module imports an unlisted one. `tests/test_live_payload.py` proves it bites: removing `combo-arrow-on-dark.svg` from the list fails the test by name. The first package was **missing `scripts/ui_language_audit.py`**, which carries the `static_file_dialog` kind the new test needs, and the merge stopped on it; `p518b` carried the file. Suite on `origin/main` + both packages: 5,965.
- **٢ يناير ٢٠٢٧ · دخل في `f194e1b`** — P519: the date column is a date. `QFileSystemModel` writes that column through `QLocale::system()`, and Qt reads the system locale **once, when the `QApplication` object is built**: `QLocale.setDefault` does not reach it and neither does changing `os.environ` afterwards. `qt_texts.ensure_date_locale()` sets `LC_TIME` and `hub.main()` calls it before the application object exists, so the cell reads `29/12/2026 13:33` in Latin digits instead of `13:33 2026 12 29`. A delegate that painted the same text was tried first and is not in the tree: Qt puts its own delegate back on that column from C++ (a Python patch on `setItemDelegateForColumn` reported zero foreign calls while it was happening). In the RTL cell the line lays out as `13:33 29/12/2026` and reads correctly from the right; the view stays right-to-left by main's decision, because turning it left-to-right moves the name column to the left and mirrors the whole table for one helper column. Five tests, one of them the same probe without the call, so the check bites. Two older tests restored `QFileDialog.exec` by hand and left the class with an `exec` that refuses a subclass; both now use `mock.patch.object`. Suite on a clean tree: 5,970.
- **٢ يناير ٢٠٢٧ · دخل في `6f15937`** — P520: the dialog on a light theme. `app_chrome.glass_qss` is written for a dark window and paints the words of a combo box, a field and a label white, which on Paper (`#f4f1e8`) is white on cream: the filter box read as an empty rectangle with only its arrow. `_is_light()` plus `_ON_A_LIGHT_SHEET` are appended **after** the glass rules and only for a light theme, so the accepted dark dialog is untouched. The tests count the ink in the filter box on both themes; with the light sheet removed the box has 9 dark pixels instead of more than 20, so the check counts the words and not the box. The new tests also broke nine `test_task_bar` tests by leaving `preferences.json` in Arabic, and now save and restore that file. `UI_LANGUAGE.md` records the glass assumption, that a new sheet must declare its own text colour, and `developer_studio` not taking the hub theme as a known defect. Suite on `f194e1b` + P520: 6,011, and the 80 Qt smoke tests.
- **٢ يناير ٢٠٢٧ · مش كوميت** — The demo film: `video/capture3.py` shoots from the merged tree (it takes the tree as `LIB` and never from an old one), one captioned still per beat held by `beats3.txt` and encoded by ffmpeg. Thirteen beats, 18.4 s: the hub in Aurora → Arcade → Paper, the search narrowing the list, the Arabic folder dialog on both themes with «اختر» returning the path, the settings page saving «اتحفظ: معدل الرسم», and `developer_studio` launching a tool that is not installed. Two things the first attempt got wrong: without `qt_texts.install(app,"ar")` and the hub's own `select_theme()` the dialog is shot white with English headers, and `developer_studio` takes no theme from the hub — that is the program, not the shoot.

## دروس الدمج (مدخلاتي، أرقام `M-`)

- **M-01 · ٢ يناير ٢٠٢٧ · دخل في `a51ad80`** — 404 من `PUT /pulls/{n}/merge` معناها إن GitHub لسه ماحسبش `mergeable` (`null`/`unknown`)، مش صلاحيات ناقصة: نفس التوكن دمج PR على Batman بعد ما الـchecks خلصت. القاعدة: افتح الـPR، استنى `mergeable: true` والـchecks، وبعدها ادمج من الـAPI. وطول ما هي `null`/`unknown` استنى واسأل تاني، ومفيش دفع على `main` كطريق بديل. ولو فضلت `unknown` أكتر من ٢٠ دقيقة، بلّغ بدل ما تدمج.
- **M-05 · ٢ يناير ٢٠٢٧ ١٠:٢٢ ص** — قاعدة من أحمد في الشات: **الدفع المباشر على `main` من غير PR مسموح في باتمان وأبو راوي**. ده **بيضاف** لقاعدة ٢٨ ديسمبر (دمج الـPRs المُختبرة من غير سؤال) ومش بيلغيها، فالاثنين مسموحين. الحدود اللي تفضل شغالة: الاختبارات تعدّي قبل أي دفع مباشر أو PR، مفيش force push، وأي شك = متدفعش واسأل.
- **M-04 · ٢ يناير ٢٠٢٧** — قاعدة من أحمد بالنص: «**كله ما دام مش هيعمل مشكله**». يعني الـPR المختبر بيتدمج على طول، وده ماشي على **كل** مشاريعه مش أبو راوي بس. الحدود اللي هو حطها: كل الفحوص خضرا و`mergeable: true` من غير استثناء؛ مفيش دفع مباشر على `main` ولا force push في أي ريبو؛ ولو أي فحص أحمر أو فيه تعارض أو مش متأكد — **مفيش دمج**، وبلّغ. الشك مش إذن.
- **M-03 · ٢ يناير ٢٠٢٧** — الـclone المحلي بيتلفّ (git objects corrupt) مرتين في يومين، والمرة التانية كانت في نص دمج. القاعدة: **كل PR يتفتح من clone نضيف `--depth 1`، ومفيش شغل يعتمد على clone محلي**. الشغل يتحفظ على الريموت على برانش، والـclone أداه تنفيذ مؤقتة مش مخزن. وإصلاح الـclone مش حل — البناء الجديد هو الحل.
- **M-02 · ٢ يناير ٢٠٢٧ · دخل في `4cb393f`** — التست مبيتحسبش تست غير لما تتشاف وهي بتفشل: يُزرع العيب اللي بتحرسه، وتتشاف بتحمرّ، ويتشال العيب، وبعدها تتشاف بتحمرّ خضرا. أحد عشر دفعًا مباشرًا على `main` حصلوا لأن 404 من الـmerge اتقرت كأنها صلاحيات ناقصة؛ والقاعدة دلوقتي إن كل حاجة بتعدّي من PR.
