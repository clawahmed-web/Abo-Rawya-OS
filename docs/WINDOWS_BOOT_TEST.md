# Windows boot test checkpoint

Obtain a licensed Windows 11 x64 ISO directly from Microsoft:
https://www.microsoft.com/en-us/software-download/windows11

Install xorriso and validate the ISO against the publisher's SHA256:
`python3 tests/windows_boot_media.py /path/to/windows.iso OFFICIAL_SHA256`

This checkpoint validates media only. Actual Windows installer boot with
Microsoft-enrolled OVMF, disposable QCOW2 and TPM 2.0 remains required.
No Windows media is bundled or uploaded. Mock tests are not boot evidence.

Run the manual Windows installer runtime workflow with an official direct Microsoft URL and publisher SHA256. Screenshots require human review; a running VM is not proof of Windows boot. The guest disk and TPM state are disposable.
