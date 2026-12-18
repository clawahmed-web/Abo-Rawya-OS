# Abo Rawya OS — approved 800-patch roadmap
Owner approval: 2026-12-18. This is a quality and acceptance overlay, not a reset or renumbering. All existing issue commitments, patch evidence, branches, assets and licensing rules remain in force. Existing work is never silently discarded. Unfinished items block the next dependent patch. 800 is a development budget, not evidence of readiness or a guaranteed release date.

## Baseline and immediate sequence
- Verified Patch 150 ISO: `4ecde86c8700ede0ee6fd8375daeea3700f95663`, triple QA 49745994411 and integrated ISO/BIOS/UEFI/desktop 49745994431; experimental VM only.
- Patch 151 planner: `0d78095c7af38cc2e173666a4e85591ce3590f53`, triple QA 49844467990 passed.
- Patch 152 retry: `6cb284b07aef6eee204ff12cefb97c0ba5c5d4e1`, triple QA 49825728623 passed; actual EN core/mixed and AR RTL mixed captures visually reviewed, archive 17012308966 digest verified. Main fast-forwarded; no package transaction or installer certification.
- Preserve the pending 153–158 sequence in [Installation modes](INSTALLATION_MODES.md): actual package inventory and dry-run, authorized defensive lab, profile lifecycle, storage/download estimates, installed VM tests, integrated checkpoint 158.
- Preserve the independent Windows VM launcher QA branch, Candidate 8 and delivery workflow. Its tested launcher is not proof of a native install, nor a replacement for the OS development baseline.
- Complete the current 109–158 batch before the next 50 genuine patches. Record failures and blockers rather than inflating patch counts.

## Ordered milestones (range allocations are planning targets, not completed work)
| Patches | Deliverable | Acceptance evidence |
|---|---|---|
| 001–150 | Debian/KDE, native workspace, runtime foundations, ISO checkpoint | Historical patch and ISO evidence retained; no hardware certification |
| 151–200 | Installation profiles, installer, recovery, drivers and reference-hardware alpha | 158 installed-VM integration; 200 real i7/16 GB/RTX 3050 hardware qualification, with explicit owner approval and backups before disk changes; core setup and install rollback tested |
| 201–300 | Compatibility: native Linux, Wine, Proton, Android, licensed Windows VM | Real task completion per app/game/version and runtime, isolation and lifecycle; no universal claim |
| 301–400 | Original desktop, 100 distinct functional templates, design studio, accessibility and living mascots | Template behaviors validated individually; original/user-approved six-angle assets and distinct animations, English/Arabic and keyboard/RTL checks |
| 401–500 | Abshdy AI offline and optional online integration | User-consented file/voice actions, use-case quality suite, latency, privacy and offline endurance, no claim from mock backend |
| 501–600 | GPU, gaming, performance, battery and responsiveness | Real hardware and game benchmarks, frame pacing, thermal/driver and power tests, honest compatibility matrix |
| 601–700 | Safe updating, backup/restore, recovery, security and reliability | Reproducible artifacts, signed update chain, interrupted update/recovery tests, data preservation and independent review |
| 701–800 | Beta-to-stable qualification, packaging, docs, accessibility, regression and release operations | Complete release gates; if incomplete defer stable designation, do not ship simply because patch 800 is reached |

Subdivide each range into concrete sequential patch tasks before implementation. Retain issue #1, #2, existing game matrix, Windows/Android separation, app preferences and owner mascot references. No forced third-party downloads, unlicensed Windows, proprietary asset/UI replication, anti-cheat bypass, unsafe security automation or irreversible installation.

## Professional release standards
Targets below are initially proposed engineering thresholds accepted as planning criteria, not measured achievements. Benchmarks must identify exact source SHA, hardware and OS/software versions. Revise only with dated justification and owner-visible change history. Physical hardware remains a separate gate from CI/VM.

| Area | Candidate/release measurement | Target for stable qualification |
|---|---|---|
| Source and QA | exact diff reviewed; 3 independent jobs per patch; feature-specific positive/negative tests | all applicable gates green at exact SHA; zero skipped unresolved required tests |
| Artifact integrity | ISO/EXE/package source manifest, SHA256, size, actual boot/launch, reproducibility report | 100% artifact verification; signed release/update chain; two clean repeat builds with documented nondeterminism |
| Boot and installation | 20 cold boots, BIOS/UEFI and relevant physical hardware; core-only/mixed install on disposable disks; offline/interrupted scenarios | 20/20 successful reference cold boots; p50 <= 35 s and p95 <= 60 s to interactive desktop on reference SSD (not live-ISO TCG); zero wrong-disk writes/data loss; verified recovery |
| Resource use | 5-min settled idle, log memory/CPU; record display, drivers and active services | idle RAM <= 2.5 GiB and median CPU <= 3% on reference system; publish trade-offs with optional services |
| Responsiveness | 30 repeated workspace actions including app launch, switching, settings and preview | p95 input-to-visible feedback <= 100 ms for already-loaded local controls; no >500 ms UI-thread stalls in tested controls |
| Stability | 8-hour mixed workload, repeated 3 times; suspend/resume 20 cycles; update/rollback interruption | zero OS crashes, unrecoverable hangs or data loss; 20/20 suspend/resume on qualified devices |
| Compatibility | preregistered app/version/task corpus; test install, launch, key workflow, restart, uninstall; report native/Wine/Proton/Android/VM separately | 100% critical supported corpus, >=90% overall targeted supported corpus; disclose unsupported/not tested; no universal compatibility guarantee |
| Gaming | same game build, resolution/settings/driver and hardware; 3 runs per title after warm-up; average FPS, 1% low, frame-time p95, crashes | target >=90% Windows native median FPS for supported titles and >=85% 1% lows; no anti-cheat bypass; show unsuccessful titles, do not generalize |
| Bilingual/accessibility | EN/AR screenshots and interaction at 1280x800, 1920x1080, 100/150/200% scaling; keyboard, focus, contrast and reduced motion | 100% critical flows usable in both languages including RTL, keyboard and readable labels; independent visual review |
| Security/privacy | threat model, dependency/license inventory, known advisories, least privilege, consent, integrity, rollback and isolation tests | zero unresolved known critical/high release-blocking findings; no destructive defaults or unexpected data transfer; document residual limitations |
| AI (only after actual backend) | fixed bilingual task corpus >=100 tasks, audio/consent/offline tests, separate hardware/model measurements | >=90% task completion on defined supported tasks; no unauthorized destructive action or data disclosure in test corpus; publish latency/model tradeoffs |
| Recovery | restore backed-up test dataset with SHA256 and boot after interruption / failed update | 100% byte-verified recovery on declared cases; no real-disk tests without approval |

## Competitor benchmark protocol
Compare functionality, reliability and measurable outcomes; do not copy branded interfaces, proprietary code or assets. Benchmark references: licensed Windows 11 (Windows app/gaming baseline), stable Debian KDE (same-family resource and desktop baseline), Ubuntu LTS and Linux Mint (desktop onboarding/usability), a supported Android physical device/emulator (Android app workflows). Steam/Proton on a supported Linux installation provides a game-runtime control where relevant. Record exact versions and configurations at test time; no present competitor measurements or superiority claims are asserted here.

Use the owner's i7 11th-gen, 16 GB, RTX 3050 4 GB, SSD as primary reference after approval (document capacity, GPU driver, firmware/power settings, resolution, AC status and partition setup); test an additional lower-spec and alternate GPU class before broader certification. Compare clean installs with equivalent security/update state, same files, apps and workload, no unrelated background tasks. Keep VM/host/native measurements separate. For timing collect raw samples, median, p95 and sample size; for game results include 1% lows. Use at least three identical measured repetitions, more for boot and UI as specified, and record failure counts and missing values. Before each benchmark register corpus, versions, success criteria and exclusions; do not change denominator after observing results.

| Comparison | Test workload / criterion | Baseline |
|---|---|---|
| Boot, RAM, CPU, productivity | boot to usable UI, settled idle, browser/document tasks, file copy with checksum | Windows, Debian KDE, Ubuntu/Mint |
| App and gaming | fixed original/open fixtures plus licensed target app tasks; identical game settings, frame times | Windows native and Linux Proton control |
| Desktop differentiation | timed theme creation/app change/rollback, accessible task flows, Arabic RTL, mascot pause/reduced motion | Debian KDE, Windows, Mint |
| Android | signed fixture then approved app-task corpus, install/run/resume, performance | physical Android or emulator control |
| Reliability | update/rollback, suspend, backup restore, crash recovery and data integrity | applicable consumer desktop OS baseline |

Report each measured entry as PASS / FAIL / BLOCKED / NOT TESTED with evidence path, SHA, run ID, hardware, competitor/version, raw result and threshold. A missing result is never a pass. Show relative differences and known limitations; claim superiority only for specific repeatable benchmark wins, never the whole OS from one win. New regressions (>10% deterioration of comparable median performance, or any failed critical flow) block promotion unless explicitly resolved or approved and documented without weakening safety gates. No weighted score can hide a critical failure.

## Verification and publication
The [QA policy](QA_POLICY.md) remains mandatory. Fresh exact-SHA candidate gates, feature runtime and checkpoint visual review, immutable evidence, main fast-forward only from the unchanged verified baseline. Retain old runs and retries. Each genuine patch has its own evidence and counts once. Publish full source, reproducible build instructions, artifact manifests, install/rollback instructions and release notes; do not describe a candidate as stable or deliver a broken/unverified binary as finished. Keep dated scorecards at checkpoint numbers; report blocked hardware items separately.
