# Abo Rawya OS
Independent Debian-based x86-64 hybrid desktop OS. Patch 002 adds CI build automation. ISO build and boot are not yet verified.

## Cloud build
Open the Actions tab and run **Build and inspect live ISO**. A successful run publishes an ISO and SHA256SUMS as a workflow artifact. This inspection is not a boot test.

## Local build
Use a dedicated Debian Linux build VM with internet and sufficient disk space: `sudo apt install live-build` then `sudo bash scripts/build.sh`. Never test disk installation on a production disk before backup.

See AGENTS.md and PROGRESS.md.
