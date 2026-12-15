# Abo Rawya OS — cross-chat continuation
Canonical repository: https://github.com/clawahmed-web/Abo-Rawya-OS
Authoritative development branch: main. Always read its HEAD before changing files. A QA branch is a candidate, not an approved release.
Read AGENTS.md (requirements), PROGRESS.md (patch history and blockers), docs/QA_POLICY.md (three review gates), and this handover.
Owner wants 50 real, separately committed patches per batch. Current batch is 059–108; total plan is 800. Do not inflate counts.
Last verified baseline: Patch 091, bdff6e384e8c270bab28954cfb102bf0181940cf. Real signed APK emulator and Win64 Wine fixture passed; ISO 058 remains integrated checkpoint. Continue batch 059–108.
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
059 onward: strengthen theme editor, desktop layout and customization; developer tools and runtime integration; mascot polish, real desktop compatibility; checkpoint 108.
## Current gaps
Checkpoint 045 ISO build, userspace, KDE and BIOS/UEFI tests passed; later patches and individual application compatibility still require validation. Earlier boot and Qt runner tests succeeded; no claim of verified current ISO, NVIDIA hardware compatibility, real KDE icon collisions, Abshdy AI backend, 100 complete templates or universal app compatibility. Do not install on the owner's disk without separate approval and backup.

Patch 089 candidate: read docs/GAME_COMPATIBILITY.md and inspect exact SHA triple review plus separate Android installation evidence run. Do not promote before all applicable evidence passes. Owner's seven titles are priority acceptance targets; PUBG Mobile and PC should be tested separately. No claim of game playability.

090 candidate: verify triple QA and dedicated Windows executable evidence; test mobile and PC editions separately. Do not count untested game compatibility.

091 candidate: Windows Bridge local VM controls; check exact SHA triple QA before promotion. See docs/WINDOWS_BRIDGE.md. No actual licensed Windows guest yet.

Candidate chain 092–093: verify exact SHA and all three jobs before sequential promotion. No commercial game or Windows guest boot claim.
