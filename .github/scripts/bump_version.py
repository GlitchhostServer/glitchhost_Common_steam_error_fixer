"""Hebt die Patch-Version in version.yml um 1 an und gibt sie für GitHub Actions aus."""
import os
import re
import sys
from pathlib import Path

path = Path(sys.argv[1] if len(sys.argv) > 1 else "version.yml")
text = path.read_text(encoding="utf-8")
m = re.search(r'^version:\s*["\']?(\d+)\.(\d+)\.(\d+)["\']?[ \t]*$', text, re.M)
if not m:
    sys.exit(f"Keine gültige 'version: X.Y.Z' in {path} gefunden")
major, minor, patch = map(int, m.groups())
new = f"{major}.{minor}.{patch + 1}"
path.write_text(text[: m.start()] + f"version: {new}" + text[m.end():], encoding="utf-8")
print(new)
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write(f"version={new}\n")
