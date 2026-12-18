# Abo Rawya OS
Independent Debian-based x86-64 hybrid desktop OS. Experimental, not production-ready.
## Resume development
Start from the latest verified main HEAD. Read [HANDOVER.md](HANDOVER.md), [AGENTS.md](AGENTS.md), [PROGRESS.md](PROGRESS.md) and [QA policy](docs/QA_POLICY.md). Candidate branches are not verified releases. The owner-approved [800-patch roadmap and quality benchmarks](docs/ROADMAP_800.md) govern future work.
## Cloud build
Open the Actions tab and run **Build and inspect live ISO**, or request a checkpoint. A successful build publishes an ISO, SHA256SUMS, live-payload.json and checkpoint-manifest.json as a workflow artifact (30-day retention, subject to repository limits). Verify the extracted bundle against its full source commit with `python3 scripts/checkpoint_manifest.py artifacts <source-sha> --verify`. Build verification is not boot or hardware certification. Use a disposable VM first; do not install on a production disk.
## Local build
Use a dedicated Debian Linux build VM with internet and sufficient disk space: `sudo apt install live-build` then `sudo bash scripts/build.sh`. Never test disk installation on a production disk before backup.
