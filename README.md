# Abo Rawya OS
Independent Debian-based x86-64 hybrid desktop OS. Experimental, not production-ready.
## Resume development
Start from the latest verified main HEAD. Read [HANDOVER.md](HANDOVER.md), [AGENTS.md](AGENTS.md), [PROGRESS.md](PROGRESS.md) and [QA policy](docs/QA_POLICY.md). Candidate branches are not verified releases.
## Cloud build
Open the Actions tab and run **Build and inspect live ISO**, or request a checkpoint. A successful run publishes an ISO and SHA256SUMS as a workflow artifact. QEMU tests and hardware verification are distinct gates.
## Local build
Use a dedicated Debian Linux build VM with internet and sufficient disk space: `sudo apt install live-build` then `sudo bash scripts/build.sh`. Never test disk installation on a production disk before backup.
