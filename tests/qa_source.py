import ast
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
subprocess.run(["git","diff","--check","HEAD^","HEAD"],cwd=root,check=True)
for path in sorted((root/"config").rglob("*.py"))+sorted((root/"tests").rglob("*.py")):
    ast.parse(path.read_text(encoding="utf-8"),filename=str(path))
for parent in ("scripts","tests","config/hooks"):
    for path in sorted((root/parent).rglob("*")):
        if path.is_file() and (path.suffix==".sh" or path.name.endswith(".hook.chroot")):
            subprocess.run(["bash","-n",str(path)],check=True)
print("PASS: diff, Python syntax, shell syntax; requirement review is separate")
