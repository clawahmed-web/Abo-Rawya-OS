"""Verify the actual live root filesystem, not just the requested package list."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

CRITICAL = (
    "usr/lib/abo-rawya/runtime_window.py",
    "usr/lib/abo-rawya/exe_scan.py",
    "usr/lib/abo-rawya/exe_vm_media.py",
    "usr/lib/abo-rawya/proton_engine.py",
    "usr/lib/abo-rawya/file_manager.py",
    "usr/lib/abo-rawya/file_manager_setup.py",
    "usr/lib/abo-rawya/file_manager_preview.py",
    "usr/lib/abo-rawya/hub.py",
    "usr/lib/abo-rawya/bubble.py",
    # The file dialog's own words and the arrow its combo needs: a build without these
    # ships English type names and an arrowless box, and no test on the host can see it.
    "usr/lib/abo-rawya/qt_texts.py",
    "usr/lib/abo-rawya/localization.py",
    "usr/lib/abo-rawya/icons/combo-arrow-on-dark.svg",
    "usr/lib/abo-rawya/icons/combo-arrow-on-light.svg",
    # The hub's own imports: it is in the list, so the modules it reads at start-up
    # have to be in the image too, or the first window is a traceback.
    "usr/lib/abo-rawya/a11y.py",
    "usr/lib/abo-rawya/navlog.py",
    "usr/lib/abo-rawya/themes.py",
    "usr/lib/abo-rawya/theme_store.py",
    "usr/lib/abo-rawya/preferences.py",
    "usr/lib/abo-rawya/favorites.py",
    "usr/lib/abo-rawya/settings_view.py",
    "usr/lib/abo-rawya/mascot.py",
    # The first start: the gate decides whether to ask, the launcher runs at login,
    # and the record is what keeps a machine from being asked twice.
    "usr/lib/abo-rawya/first_boot_gate.py",
    "usr/lib/abo-rawya/first_boot_launch.py",
    "usr/lib/abo-rawya/first_boot_state.py",
    "usr/lib/abo-rawya/first_boot_ui.py",
    "usr/lib/abo-rawya/first_boot_view.py",
    "usr/lib/abo-rawya/first_boot_window.py",
    "etc/xdg/autostart/abo-rawya-first-boot.desktop",
    # An update that never finished is settled before the first start asks anything.
    "usr/lib/abo-rawya/update_at_start.py",
    "usr/lib/abo-rawya/update_decision.py",
    "usr/lib/abo-rawya/update_run.py",
    "usr/lib/abo-rawya/update_page.py",
    "usr/lib/abo-rawya/update_ui.py",
    "usr/lib/abo-rawya/update_decision_window.py",
    "usr/lib/abo-rawya/interrupted_update.py",
    "usr/lib/abo-rawya/snapshot_verify.py",
    "usr/lib/abo-rawya/update_transaction.py",
    # The installer: the steps in order, the review, the screen, and the window.
    "usr/lib/abo-rawya/activity_log.py",
    "usr/lib/abo-rawya/disk_write_guard.py",
    "usr/lib/abo-rawya/installer_profile_document.py",
    "usr/lib/abo-rawya/install_flow.py",
    "usr/lib/abo-rawya/install_preflight.py",
    "usr/lib/abo-rawya/install_profiles.py",
    "usr/lib/abo-rawya/install_locale.py",
    "usr/lib/abo-rawya/install_readiness.py",
    "usr/lib/abo-rawya/install_review.py",
    "usr/lib/abo-rawya/install_review_ui.py",
    "usr/lib/abo-rawya/install_window.py",
    "usr/lib/abo-rawya/install_write.py",
    "usr/lib/abo-rawya/install_launch.py",
    "usr/lib/abo-rawya/window_title.py",
    "usr/share/applications/abo-rawya-exe-review.desktop",
    "usr/share/applications/abo-rawya-installer.desktop",
)


def installed_packages(status):
    packages = set()
    for block in status.split("\n\n"):
        fields = {}
        for line in block.splitlines():
            if line and not line[0].isspace() and ":" in line:
                key,value = line.split(":",1)
                fields[key] = value.strip()
        if fields.get("Status") == "install ok installed" and fields.get("Package"):
            packages.add(fields["Package"])
    return packages


def requested_packages(text):
    result = set()
    for line in text.splitlines():
        line = line.partition("#")[0].strip()
        if not line:
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+",line):
            raise ValueError("Unsupported package-list syntax: "+line)
        result.add(line)
    if not result:
        raise ValueError("Empty package list")
    return result


def verify(root, read):
    root = Path(root)
    requested = requested_packages((root/"config/package-lists/rawya.list.chroot").read_text())
    installed = installed_packages(read("var/lib/dpkg/status").decode("utf-8"))
    missing = requested-installed
    if missing:
        raise ValueError("Missing installed packages: "+", ".join(sorted(missing)))
    hashes = {}
    for name in CRITICAL:
        expected = (root/"config/includes.chroot"/name).read_bytes()
        actual = read(name)
        if not actual or actual != expected:
            raise ValueError("Live payload differs from source: "+name)
        hashes[name] = hashlib.sha256(actual).hexdigest()
    return {"requested_installed":sorted(requested),"installed_package_count":len(installed),"verified_files":hashes}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("squashfs",type=Path)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    def read(name):
        return subprocess.run(["unsquashfs","-cat",str(args.squashfs.absolute()),name],
                              capture_output=True,check=True,timeout=60).stdout
    report=verify(args.root,read)
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("PASS: live root contains all requested installed packages and exact critical source files")


if __name__=="__main__":main()
