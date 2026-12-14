"""Verification of APK signatures, not publisher trust or malware detection."""
from dataclasses import dataclass
import shutil,subprocess
from android_review import review_apk
from pathlib import Path
@dataclass(frozen=True)
class Signature:
    state:str
    detail:str
def verify(path,finder=shutil.which,runner=subprocess.run):
    review_apk(path)
    tool=finder("apksigner")
    if not tool:return Signature("unavailable","APK signature not verified: apksigner unavailable")
    try:
        r=runner([tool,"verify","--print-certs",str(Path(path).absolute())],capture_output=True,text=True,timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return Signature("unavailable","APK signature verification could not complete")
    if r.returncode:return Signature("failed","APK signature verification failed")
    return Signature("verified","APK cryptographic signature verified; publisher trust not established")
