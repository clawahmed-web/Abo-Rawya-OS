# Abo Rawya OS — cross-chat continuation
Canonical repository: https://github.com/clawahmed-web/Abo-Rawya-OS
Authoritative development branch: main. Always read its HEAD before changing files. A QA branch is a candidate, not an approved release.
Read AGENTS.md (requirements), PROGRESS.md (patch history and blockers), docs/QA_POLICY.md (three review gates), and this handover.
Owner wants 50 real, separately committed patches per batch. Current batch is 109–158; total plan is 800. Do not inflate counts.
Last verified baseline: Patch 154, 2376a697171debad8d3acfb2d20b0592266e79b2. Triple QA 50324399181 passed and three actual defensive lab screenshots visually verified. Checkpoint ISO 150 verified in QEMU with KDE, BIOS and UEFI; no physical device/install certification.
Full source link for any patch: https://github.com/clawahmed-web/Abo-Rawya-OS/tree/<verified SHA>
Commit changes link: https://github.com/clawahmed-web/Abo-Rawya-OS/commit/<verified SHA>
Always report exact immutable source link, CI evidence, and unresolved limitations. Never count a pending candidate.
## Continue
1. Inspect main HEAD and existing qa/patch-NNN branches and actions; do not start from scratch or touch other repos.
2. Resolve existing failed/pending gates before promoting candidate. Read exact diff and feature requirements.
3. Create a separate candidate commit based on main, run the three gates plus any additional feature tests, then fast-forward main only after success and unchanged parent.
4. Maintain PROGRESS.md, this handover when necessary, and actual test evidence. Keep full source in GitHub, not solely in a chat.
5. Request full ISO builds at checkpoints and check the QEMU userspace, graphical and firmware evidence; verify actual screenshots and real hardware separately. Do not promise all Windows or Android apps work.
## Next feature order
109 onward: local VM engine, bounded resource planning, licensed guest provisioning and actual boot evidence; Android and Windows compatibility, desktop and mascot improvements; checkpoint 158.
## Current gaps
Checkpoint 045 ISO build, userspace, KDE and BIOS/UEFI tests passed; later patches and individual application compatibility still require validation. Earlier boot and Qt runner tests succeeded; no claim of verified current ISO, NVIDIA hardware compatibility, real KDE icon collisions, Abshdy AI backend, 100 complete templates or universal app compatibility. Do not install on the owner's disk without separate approval and backup.

Patch 089 candidate: read docs/GAME_COMPATIBILITY.md and inspect exact SHA triple review plus separate Android installation evidence run. Do not promote before all applicable evidence passes. Owner's seven titles are priority acceptance targets; PUBG Mobile and PC should be tested separately. No claim of game playability.

090 candidate: verify triple QA and dedicated Windows executable evidence; test mobile and PC editions separately. Do not count untested game compatibility.

091 candidate: Windows Bridge local VM controls; check exact SHA triple QA before promotion. See docs/WINDOWS_BRIDGE.md. No actual licensed Windows guest yet.

Candidate chain 115–117: verify exact SHAs and all three jobs before promotion. ISO 108 passed all boot checks; no Windows guest installed. Next build bounded UEFI/TPM VM configuration from explicitly selected media and new disk, verify actual libvirt integration before claiming guest creation.

## Next checkpoint and installation profiles
After Patch 149 triple QA passes, promote it, then prepare Patch 150 by updating release/iso-build-request.txt. Do not certify Checkpoint 150 until exact-source ISO build, payload/manifest, QEMU userspace, graphical desktop evidence and BIOS/UEFI gates pass. Review screenshots. No physical hardware or disk installation claim. After the checkpoint, implement [Issue #2](https://github.com/clawahmed-web/Abo-Rawya-OS/issues/2): optional multi-select installation profiles and authorized defensive Cybersecurity Lab. Preserve core security and show real package transaction status; no forced optional downloads or unsafe automation.

## Owner-approved roadmap (2026-12-18)
Read docs/ROADMAP_800.md. Targets and benchmark protocol are mandatory planning criteria, not claimed measurements. Maintain the existing sequence, not a restart. Patch 153 candidate implements trusted local inventory and read-only APT simulation. Review all gates and actual package-review screenshot at exact SHA before promotion; then 154 defensive lab interface; 155 profile lifecycle; 156 storage estimates; 157 installed VM; 158 integrated checkpoint. Keep VM launcher QA separate and preserve all previous branches and artifacts. Patch 200 is reference hardware alpha, subject to owner approval and backup before any physical disk modification.

Patch 153 is verified and promoted. Patch 154 candidate provides Settings defensive lab inventory and consent-gated bounded local file integrity verification; see docs/DEFENSIVE_LAB.md. Validate exact-SHA triple QA and all three actual UI screenshots before promotion. Next 155 profile lifecycle; never claim an isolated lab or actual package install from this patch.

Patch 154 verified. Patch 155 candidate implements per-user desired-profile lifecycle with explicit revised selections/history/restore and atomic guarded preference commits. No real package apply/remove. Read docs/PROFILE_LIFECYCLE.md and verify exact-SHA three gates plus actual transition/history/RTL restore screenshot before promotion. Next remains 156 estimates, 157 installed-VM tests, 158 integrated checkpoint. Preserve current ISO, VM launcher branch and approved roadmap.
\n\nPatch 156 candidate is on `qa/patch-156`: offline local-APT-cache package archive and additional installed-size estimates integrated into Settings → Installation modes. It does not refresh indexes, access the network, download or install packages; unknown sizes are surfaced and dependency/filesystem overhead is excluded. Candidate source SHA is tracked by the latest branch head; rerun exact-SHA three gates and actual Qt/VM visual review before promotion. Next planned Patch 157 remains installed-VM lifecycle tests, then Patch 158 integrated checkpoint. Acceptance remediation Issue #6 remains open; do not claim networking, Arabic, Top Bubble or responsiveness fixes yet.


Patch 156 exact-SHA triple QA passed at `3e47719269f7c1d6b74a28c7484f540bae473383` (run `50494691686`, all three jobs SUCCESS). This is CI/fixture evidence only; keep candidate unpromoted until required visual/VM review. Patch 157 candidate is on `qa/patch-157` from the Patch 156 candidate head; it adds lifecycle safety tests for existing local libvirt guests. It does not provision or boot Windows. Continue with exact-SHA three gates, then Patch 158 integrated checkpoint. Issue #6 remediation remains open.

Patch 157 exact SHA `49e8bef8930e288bba13f988d47d612464da7da0` passed all three jobs in triple review `50497712798`. Open draft PR #7 targets qa/patch-156. Patch 158 candidate is on qa/patch-158, child of Patch 157; integrated acceptance ledger is docs/INTEGRATED_CHECKPOINT_158.md. Do not promote until exact-SHA QA and manual visual/disposable-VM acceptance are complete. Issue #6 networking, Arabic/RTL, Top Bubble and responsiveness blockers remain open.


Patch 159 candidate on `qa/patch-159` is a child of Patch 158 (`108ed2e2ab655ad20ccc9becafb9c0b685b01f1d`). It replaces the oversized Top Bubble row with a 300px compact pill, moves Workspace into expanded shortcuts, uses a 560px expanded layout, and adds tested geometry helpers. Require exact-SHA three gates plus owner visual review; do not claim actual desktop appearance from offscreen tests alone.


Patch 159 exact head `cc52bfb32847f83edf33a83f224a4819c4c603cb` passed all three independent review jobs in run `50505414740`; PR #9 remains draft/unmerged pending owner KDE visual review and real VM acceptance. Patch 160 candidate branches from that exact head and adds a single e1000e NIC attached to libvirt's `default` NAT network for newly generated Windows guest definitions. See `docs/VM_GUEST_NETWORKING.md`. This does not activate/create the host network and does not prove guest internet. Exact-SHA three gates and disposable-VM DHCP/DNS/internet validation are pending. Keep PRs #7–#9 draft/unmerged until required acceptance gates pass.


Patch 160 exact corrected SHA `20bd362d2c33f2c64e86933ac84a672a1be6c822` passed all three independent QA jobs in run `50507132003`; PR #10 remains draft/unmerged pending disposable-VM validation of host NAT, DHCP, DNS and internet. Patch 161 candidate is on `qa/patch-161`, parent Patch 160. It adds generated English/Egyptian Arabic locales, Noto fonts, XKB `us,ara` with Alt+Shift, and IBus/m17n packages. See `docs/ARABIC_LOCALIZATION.md`. Verify exact-SHA triple QA and real KDE graphical/RTL behavior before promotion; config tests alone do not establish desktop usability.


Patch 161 exact head `cae40ff95d00a38727678df62a2252cfe18375fc` passed all three independent QA jobs in run `50572931002`. PR #11 is draft/unmerged pending owner-visible KDE/VM acceptance; CI does not prove full RTL rendering, login-screen behavior or physical keyboard switching. See `docs/ARABIC_LOCALIZATION.md`.


Patch 162 candidate is on `qa/patch-162`, based on Patch 161 exact reviewed head. It adds a read-only libvirt default-network inspection and explicit-confirmation start action restricted to local libvirt and a verified NAT network XML; see `docs/VM_GUEST_NETWORKING.md`. No network autostart, host bridge, firewall edits or physical LAN exposure. Triple QA and disposable-VM DHCP/DNS/internet acceptance are pending.


Patch 162 corrected exact head `ff48d647f32a216300b35ff1e52fc932b4adcb40` passed all three QA jobs in run `50578225650`; PR #12 has the evidence comment and remains Draft/unmerged. CI fixtures do not establish real guest DHCP/DNS/internet. Continue only after reading current main and the sequential candidate chain; do not promote around unresolved owner acceptance.


## Patch 165 continuation (2026-12-20)
- Patch 164 candidate head: `604d96f20eca3d8d72cc5fe53a6b63fe32b89775`, PR #14, Draft. Do not treat it as main or owner-accepted; its guest NIC inspection is read-only and does not prove DHCP/DNS/internet.
- Patch 165 candidate: branch `qa/patch-165`, PR #15 targets `qa/patch-164`. Exact current head: `4514aeb01a6352b66856501f767d4415ad5c93cd`. Adds read-only local libvirt DHCP lease inspection for the selected guest, IPv4/IPv6 parsing, Windows Bridge action, positive/negative tests, and documentation. No host/guest network configuration changes.
- Local isolated tests: 4/4 passed. Exact-SHA CI run `50592120512`: Review 1 source/syntax SUCCESS; Review 2 functional/negative SUCCESS; Review 3 fresh regression/runtime still IN_PROGRESS at last check. Do not count as verified until Review 3 completes successfully.
- Main remains at `b89ab9c01ee205e97d54a72894a1de900c475c10`; candidate chain 156–165 is not promoted. Issue #6 remains open. No claim of real guest DHCP lease, DNS resolution, internet, full RTL, visual KDE acceptance, or real VM boot until actual disposable-VM/manual evidence exists.
- Next: refresh exact-SHA run/checks for PR #15 and PR #14, inspect all results and annotations; correct failures on fresh retry branch if needed. Keep each subsequent patch sequential, separate, and exact-SHA reviewed. No merging to main around unresolved acceptance gates.
