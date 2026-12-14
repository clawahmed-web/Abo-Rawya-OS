# Abo Rawya OS — cross-chat continuation
Canonical repository: https://github.com/clawahmed-web/Abo-Rawya-OS
Authoritative development branch: main. Always read its HEAD before changing files. A QA branch is a candidate, not an approved release.
Read AGENTS.md (requirements), PROGRESS.md (patch history and blockers), docs/QA_POLICY.md (three review gates), and this handover.
Owner wants 50 real, separately committed patches per batch. Current batch is 009–058; total plan is 800. Do not inflate counts.
Last verified baseline when writing this handover: Patch 033, 480cccd91a3c9b593a825dc788da8b1482ddc28b. Its three jobs passed: https://github.com/clawahmed-web/Abo-Rawya-OS/actions/runs/49340933611. Patch 034 is the next candidate; inspect its actual branch, exact SHA, diff and CI before promoting.
Full source link for any patch: https://github.com/clawahmed-web/Abo-Rawya-OS/tree/<verified SHA>
Commit changes link: https://github.com/clawahmed-web/Abo-Rawya-OS/commit/<verified SHA>
Always report exact immutable source link, CI evidence, and unresolved limitations. Never count a pending candidate.
## Continue
1. Inspect main HEAD and existing qa/patch-NNN branches and actions; do not start from scratch or touch other repos.
2. Resolve existing failed/pending gates before promoting candidate. Read exact diff and feature requirements.
3. Create a separate candidate commit based on main, run the three gates plus any additional feature tests, then fast-forward main only after success and unchanged parent.
4. Maintain PROGRESS.md, this handover when necessary, and actual test evidence. Keep full source in GitHub, not solely in a chat.
5. Request full ISO builds at checkpoints and check the QEMU userspace, graphical and firmware evidence; verify actual screenshots and real hardware separately. Do not promise all Windows or Android apps work.
## Next feature order (subject to verified blockers)
034: connect all existing Rawya tools in a native launcher and test their routing.
035 onward: mascot file-reader and trash feedback animation, real Qt interactions, theme schema and editor, Android and Windows runtime fixture verification; implement one bounded feature per patch, no placeholders.
## Current gaps
Latest integrated ISO with all recent components, Wine and Java still requires validation. Earlier boot and Qt runner tests succeeded; no claim of verified current ISO, NVIDIA hardware compatibility, real KDE icon collisions, Abshdy AI backend, 100 complete templates or universal app compatibility. Do not install on the owner's disk without separate approval and backup.
