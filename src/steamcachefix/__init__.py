"""Glitchhost Common Steam Error Fixer."""
import re
from pathlib import Path

APP_NAME = "Glitchhost Common Steam Error Fixer"


def _read_version() -> str:
    # 1) Im Build von der CI erzeugt (siehe .github/workflows/build.yml)
    try:
        from ._version import __version__ as v

        return v
    except ImportError:
        pass
    # 2) Entwicklung: version.yml im Projektstamm
    try:
        text = (Path(__file__).resolve().parents[2] / "version.yml").read_text(encoding="utf-8")
        m = re.search(r'^version:\s*["\']?([0-9A-Za-z.+-]+)', text, re.M)
        if m:
            return m.group(1)
    except OSError:
        pass
    return "dev"


__version__ = _read_version()
