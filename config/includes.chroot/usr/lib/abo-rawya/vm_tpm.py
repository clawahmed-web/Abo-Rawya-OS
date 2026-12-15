"""Read-only swtpm capability probe; does not create TPM state."""
import shutil
import subprocess
import json

def probe(finder=shutil.which, runner=subprocess.run):
    tool=finder("swtpm")
    if not tool:
        return False,"swtpm is not installed"
    try:
        result=runner([tool,"socket","--print-capabilities"],capture_output=True,text=True,timeout=5,check=True)
        features=json.loads(result.stdout).get("features",[])
        if isinstance(features,list) and "tpm-2.0" in features:
            return True,"Virtual TPM 2.0 supported by swtpm; guest not configured"
        return False,"TPM 2.0 capability not reported"
    except (OSError,ValueError,AttributeError,subprocess.SubprocessError):
        return False,"Unable to verify swtpm capabilities"
