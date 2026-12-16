#!/usr/bin/env bash
set -euo pipefail
source_dir="$(realpath "$1")"
out="$(realpath -m "$2")"
mkdir -p "$out"
python3 scripts/checkpoint_manifest.py "$source_dir" 4ecde86c8700ede0ee6fd8375daeea3700f95663 --verify
shopt -s nullglob
isos=("$source_dir"/*.iso)
[[ ${#isos[@]} == 1 ]]
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
xorriso -osirrox on -indev "${isos[0]}" -extract /live "$tmp/live" >"$tmp/extract.log" 2>&1
kernels=("$tmp/live"/vmlinuz*)
initrds=("$tmp/live"/initrd*)
[[ ${#kernels[@]} == 1 && ${#initrds[@]} == 1 ]]
cp "${kernels[0]}" "$out/vmlinuz"
cp "${initrds[0]}" "$out/initrd.img"
mkdir "$tmp/root"
printf '/ union\n' >"$tmp/root/persistence.conf"
truncate -s 12G "$tmp/fs"
mkfs.ext4 -q -F -L persistence -d "$tmp/root" "$tmp/fs"
truncate -s $((12*1024*1024*1024+2*1024*1024)) "$tmp/disk"
printf 'label: dos\nstart=2048, size=25165824, type=83\n' | sfdisk "$tmp/disk"
dd if="$tmp/fs" of="$tmp/disk" bs=1M seek=1 conv=notrunc,sparse status=none
qemu-img convert -c -O qcow2 "$tmp/disk" "$out/persistence-template.qcow2"
qemu-img check "$out/persistence-template.qcow2"
python3 - "$source_dir" "$out" <<'PY'
import hashlib,json,sys
from pathlib import Path
source,out=map(Path,sys.argv[1:])
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
iso=next(source.glob("*.iso"))
files={name:digest(out/name) for name in ("vmlinuz","initrd.img","persistence-template.qcow2")}
files["rawya.iso"]=digest(iso)
(out/"vm-assets.json").write_text(json.dumps({"source_commit":"4ecde86c8700ede0ee6fd8375daeea3700f95663","sha256":files},indent=2)+"\n")
PY
