# Windows boot test checkpoint

Obtain a licensed Windows 11 x64 ISO directly from Microsoft:
https://www.microsoft.com/en-us/software-download/windows11

Install xorriso and validate the ISO against the publisher's SHA256:
`python3 tests/windows_boot_media.py /path/to/windows.iso OFFICIAL_SHA256`

This checkpoint validates media only. Actual Windows installer boot with
Microsoft-enrolled OVMF, disposable QCOW2 and TPM 2.0 remains required.
No Windows media is bundled or uploaded. Mock tests are not boot evidence.

Run the manual Windows installer runtime workflow with an official direct Microsoft URL and publisher SHA256. Screenshots require human review; a running VM is not proof of Windows boot. The guest disk and TPM state are disposable.

Automatic candidate pushes now run runtime QA. Set repository Actions variable WINDOWS_ISO_URL to a fresh official direct URL and WINDOWS_ISO_SHA256 to the matching publisher digest. Default digest is the English x64 value retrieved from https://www.microsoft.com/en-us/software-download/windows11 on 2026-12-15; override when media changes. Missing URL fails explicitly.

Official ISO discovery workflow enumerates public Microsoft links for review. It does not submit registration forms or treat discovered links as verified ISO media. Use the matching evaluation SHA256, never the retail default for evaluation media.

Retry4 supersedes the retail default: official Evaluation Center EN-US Enterprise x64 link 2382600 and Microsoft KB5130867 SHA256 BC3F24086EBADC94489066B5AD78089E2CF5C3491E90E790BB81A2B199C10E38. Redirects restricted to official HTTPS Microsoft hosts. Evaluation registration and license terms apply. Actual download and boot pending.

Retry5: use 7z UDF listing rather than ISO9660-only xorriso listing; install p7zip-full. Exact normalized installer paths remain mandatory.

Retry6: actual screenshot boot-5 from run 49517683443 shows CD boot prompt timeout. QMP running is not proof of installer boot. Send Enter during initial ten seconds and capture twelve frames. Review screenshots before promotion.

Retry7: prefer accessible KVM, otherwise TCG; explicit standard VGA and 30 captures at 30-second intervals. Black screens in retry6 do not establish installer boot. Acceleration is recorded in evidence.
Retry8 verified: KVM, all 30 frames show language settings. Patch 126 adds one Enter and before/after screenshots; human review must confirm actual page transition, not just QMP success.
Patch 126 visual review confirms language settings to keyboard settings. Patch 127 adds one additional Enter and setup-options capture; review actual screen before promotion.
Patch 128: quick profile captures 12 frames at 15 seconds; full default retains 30 frames at 30 seconds. Both retain TPM, status and interaction evidence. Quick does not replace full stability checkpoints. Visual approval required.
Patch 129 adds screenshot integrity and distinctness checks. Different hashes do not prove correct screen semantics; visual review remains mandatory.
