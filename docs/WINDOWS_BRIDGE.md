# Windows Bridge
Linux remains host and KDE remains desktop. Prefer native Linux, Wine/Proton or Android for compatible applications. For Windows-only apps use a licensed local QEMU/KVM guest through libvirt. Patch 091 provides local guest listing, explicit selection, consent-gated start and graceful shutdown. It does not create a guest, install Windows, identify the guest OS automatically, attach disks, change GPU bindings, or expose guest apps as seamless windows. These are future separately tested integrations. User must supply a correctly licensed guest; no Windows image in repository.

Initial resource planning for owner's 16 GB host: start with 8 GB guest RAM and 4 virtual CPUs for ordinary tasks, adjust after measurement. Gaming may need more memory and physical GPU access. GPU passthrough requires hardware and IOMMU support; no automatic GPU assignment. Existing 100 GB free disk estimate may be inadequate for Windows plus large PC games. VM support does not guarantee anti-cheat support; no workarounds for restrictions.

Evidence: 089 actual Android emulator fixture success, not Waydroid. 090 actual Win64 executable through Wine 9.0 on CI success (49419893951), not a Windows guest or a game. 091 tests command generation and native GUI using simulated libvirt responses. Real Windows boot and game tests are not yet verified.

092: an explicit console action opens virt-viewer for a running selected local guest only. This is a full VM display, not seamless RemoteApp integration; tests mock the viewer launch.

093: client packages are in the next ISO recipe; regression includes real virsh discovery against the libvirt test driver and a viewer version check. Not a Windows VM boot. The host hypervisor and a licensed guest still need configuration.

094: read-only local host readiness panel for client/hypervisor tools, KVM device access, RAM and free space. Home filesystem free space is not necessarily the guest storage pool; GPU and guest compatibility are not verified.

109: adds the local hypervisor and UEFI package recipe. Regression boots an actual tiny self-authored BIOS guest under QEMU TCG and creates a QCOW2 fixture. Does not provision Windows, configure host permissions, verify KVM acceleration, or change physical disks. Packages will be in a subsequent ISO, not checkpoint 108.

110: conservative resource planner reserves half host RAM and logical CPUs, plus 32 GiB of free storage. At 16 GiB RAM, 8 logical CPUs, 100 GiB free it recommends 8 GiB / 4 vCPUs / 68 GiB virtual disk. This is a planning minimum, not sufficient proof for Office, Adobe or games; no actual storage is allocated.

111: resource estimate exposed in Windows Bridge using host RAM, logical CPU count and free space on the home filesystem. This is only a recommendation and allocates no VM resources.

112: new standalone sparse QCOW2 creation with no backing image, 64–512 GiB virtual capacity, 32 GiB host reserve at creation time and atomic no-overwrite publication. Capacity check is not an ongoing space reservation. CI uses real qemu-img and simulated capacity in a temporary directory. No physical disk or Windows install.

113: Windows Bridge explicitly selects a new QCOW2 destination, checks resources on the chosen destination filesystem, and asks for confirmation before creating an empty image. UI test uses injected creator; real disk creation is tested in 112. Windows installation still separate.

114: read-only ISO9660 primary descriptor inspection for user-supplied installer images; returns volume label and byte count. It does not authenticate Microsoft media, prove bootability, support UDF-only images, or mount/install anything. Windows licensing and source verification remain the owner's responsibility.

115: explicit installer ISO selection and structural review in the bridge, with invalid selection clearing the prior media. No mounting, installation or publisher verification.

116: read-only QCOW2 inspection checks a regular image header, rejects backing/external data files before qemu-img, and confirms standalone virtual capacity. Real qemu-img inspection added to disposable fixture. Does not check that a disk is unused or empty; no guest attachment yet.

117: explicitly review a standalone QCOW2 file in Windows Bridge; show capacity and clear stale selection after invalid input. Neither attaching existing images nor starting Windows is authorized by review. UI tests use simulated inspector; actual qemu-img inspection is covered separately.

118: host readiness reports matching OVMF code and variable template files. Does not validate firmware contents or enable Secure Boot, define a VM, or write NVRAM.

119: query swtpm socket capabilities with a five-second timeout; report TPM 2.0 support only when explicitly advertised. No TPM state, guest attachment or Windows boot yet.

120: distinguish Secure Boot-capable OVMF filenames and matching Microsoft-key template from ordinary firmware. File presence is not proof of keys or enforcement. No guest NVRAM modification.

121: preview libvirt guest XML after disk/media review and TPM capability check. Secure Boot loader and NVRAM template, SMM, TPM 2.0 emulator and local-only VNC. No persistent VM or NVRAM created; real firmware enforcement requires boot evidence.

122: review XML then explicitly confirm libvirt define --validate; no automatic start. Existing name rejected and resulting UUID verified. Actual firmware boot evidence pending.

122 retry: serialize Rawya same-user creation requests with an advisory lock. Other libvirt clients are not serialized; unique UUID and libvirt conflict checks remain required.

138 candidate: Universal Runtime offers Prepare Windows VM transfer ISO only for a VM-review recommendation with xorriso detected. After explicit consent, a scanned and reviewed EXE is packaged as APP.EXE in a standalone ISO; the extracted payload is checked against the approved hash, and the new ISO is published without overwriting an existing file. Attach the ISO read-only using the local VM manager to a disposable licensed Windows guest with networking, host shares and clipboard disabled. Run APP.EXE manually inside the guest. The export does not verify those guest settings, attach media, install Windows, start a VM, or automatically execute an application. Only single-file applications are supported by this handoff; companion DLLs and installers with external dependencies require later work.


169: Windows Bridge adds a consolidated read-only guest network diagnosis. It combines libvirt NIC definitions, DHCP leases, QEMU guest-agent interfaces and guest-agent capability information; correlates DHCP and guest addresses when both snapshots are available; and preserves partial evidence when a source is unavailable. It performs no DNS, gateway, TLS or internet probe and makes no guest or host changes. See docs/VM_NETWORK_DIAGNOSTICS.md.


170: export the latest consolidated read-only network diagnosis as UTF-8 JSON via an explicit save dialog and atomic file write. Guest selection/connection changes invalidate the cached report. The exported file may contain guest UUID, MAC and private IP details; inspect before sharing. No automatic upload is performed. See docs/VM_NETWORK_REPORT_EXPORT.md.


175: Windows Bridge can review an exported offline comparison summary from a local JSON file. The importer is bounded to 2 MiB, validates the exact versioned allowlist, rejects duplicate keys/non-finite numbers/unknown fields and displays plain text only. It does not contact a guest or network. See docs/VM_NETWORK_REPORT_EXPORT.md.

176: harden the offline comparison-summary parser against unencodable Python strings and lone Unicode surrogates, and validate that configurable byte limits are positive integers (excluding booleans/floats). Add malformed-Unicode and invalid-limit regression tests. No guest, libvirt or network access is involved.
