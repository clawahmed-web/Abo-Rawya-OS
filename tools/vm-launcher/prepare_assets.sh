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
source tests/lib/cleanup.sh
trap 'rawya_remove_temp "$tmp"' EXIT
# This bundle is pinned to the exact verified Checkpoint 150 ISO. Its live
# directory has both aliases and versioned files; extract the latter only.
kernel_version="6.12.121+deb13-amd64"
for name in "vmlinuz-$kernel_version" "initrd.img-$kernel_version"; do
    xorriso -osirrox on -indev "${isos[0]}" -extract "/live/$name" "$tmp/$name"
    [[ -f "$tmp/$name" && ! -L "$tmp/$name" && -s "$tmp/$name" ]]
done
cp "$tmp/vmlinuz-$kernel_version" "$out/vmlinuz"
cp "$tmp/initrd.img-$kernel_version" "$out/initrd.img"
echo "PASS: extracted exact checkpoint kernel and initrd without alias ambiguity"
mkdir "$tmp/root"
printf '/ union\n' >"$tmp/root/persistence.conf"
truncate -s 12G "$tmp/fs"
mkfs.ext4 -q -F -L persistence -d "$tmp/root" "$tmp/fs"
e2fsck -fn "$tmp/fs"
[[ "$(debugfs -R 'cat /persistence.conf' "$tmp/fs" 2>/dev/null)" == "/ union" ]]
echo "PASS: persistence filesystem and configuration verified"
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
