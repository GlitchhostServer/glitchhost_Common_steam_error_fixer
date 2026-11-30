"""Installation ins Linux-Startmenü (nur für das gebaute PyInstaller-Binary)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import APP_NAME
from .steam import clean_env

APP_ID = "glitchhost-steam-error-fixer"
SETTINGS_KEY = "linux_install_declined"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def target_dir() -> Path:
    return data_home() / APP_ID


def target_bin() -> Path:
    return target_dir() / APP_ID


def desktop_file() -> Path:
    return data_home() / "applications" / f"{APP_ID}.desktop"


def icon_root() -> Path:
    return data_home() / "icons" / "hicolor"


def is_applicable() -> bool:
    """Nur unter Linux und nur im gebauten Binary sinnvoll."""
    return sys.platform.startswith("linux") and bool(getattr(sys, "frozen", False))


def running_from_target() -> bool:
    try:
        return Path(sys.executable).resolve() == target_bin().resolve()
    except OSError:
        return False


def version_file() -> Path:
    return target_dir() / "version"


def current_version() -> str:
    from . import __version__

    return __version__


def installed_version() -> str | None:
    try:
        return version_file().read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def parse_version(v: str | None) -> tuple[int, ...] | None:
    """'1.2.3' -> (1, 2, 3); 'dev'/ungültig -> None."""
    if not v:
        return None
    parts = v.strip().lstrip("v").split(".")
    try:
        return tuple(int(p) for p in parts)
    except ValueError:
        return None


def needs_update() -> bool:
    """True, wenn diese Version neuer ist als die installierte."""
    current = parse_version(current_version())
    if current is None:  # Entwicklungsversion
        return False
    installed = parse_version(installed_version())
    return installed is None or current > installed  # unbekannte alte Installation -> erneuern


def is_installed() -> bool:
    return target_bin().exists() and desktop_file().exists()


def icons_source() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base / "assets" / "icons"


def _run_quiet(cmd: list[str]) -> None:
    if shutil.which(cmd[0]):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=clean_env(), check=False)


def _refresh_caches() -> None:
    _run_quiet(["update-desktop-database", str(desktop_file().parent)])
    _run_quiet(["gtk-update-icon-cache", "-f", "-t", str(icon_root())])


def install(source: Path | None = None, icons: Path | None = None) -> Path:
    """Kopiert Programm und Icons an die richtigen Stellen und legt den
    Startmenü-Eintrag an. Gibt den Pfad der installierten Programmdatei zurück."""
    source = Path(source or sys.executable)
    icons = Path(icons or icons_source())
    target = target_bin()

    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".new")
    shutil.copy2(source, tmp)
    tmp.chmod(0o755)
    os.replace(tmp, target)  # atomar; funktioniert auch, wenn die alte Version läuft

    if icons.is_dir():
        for icon in sorted(icons.glob("*x*.png")):
            dest = icon_root() / icon.stem / "apps" / f"{APP_ID}.png"
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(icon, dest)

    exec_path = str(target).replace("%", "%%")
    desktop = desktop_file()
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Version=1.0\n"
        f"Name={APP_NAME}\n"
        "GenericName=Steam Error Fixer\n"
        "Comment=Steam-Bibliotheken verwalten und häufige Steam-Fehler beheben\n"
        "Comment[en]=Manage Steam libraries and fix common Steam errors\n"
        f'Exec="{exec_path}"\n'
        f"Icon={APP_ID}\n"
        "Terminal=false\n"
        "Categories=Utility;\n"
        "Keywords=Steam;Cache;Manifest;Library;Fix;\n"
        "StartupNotify=true\n",
        encoding="utf-8",
    )
    desktop.chmod(0o644)
    version_file().write_text(current_version() + "\n", encoding="utf-8")
    _refresh_caches()
    return target


def uninstall() -> None:
    desktop_file().unlink(missing_ok=True)
    shutil.rmtree(target_dir(), ignore_errors=True)
    for icon in icon_root().glob(f"*/apps/{APP_ID}.png"):
        icon.unlink(missing_ok=True)
    _refresh_caches()


def restart(program: Path) -> None:
    """Startet die installierte Version als neuen, unabhängigen Prozess."""
    env = clean_env()
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"  # frisch entpacken statt Eltern-Verzeichnis
    subprocess.Popen(
        [str(program)],
        env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True,
    )


def offer_install() -> bool:
    """Fragt nach der Installation bzw. aktualisiert eine ältere Installation
    automatisch. Gibt True zurück, wenn installiert und neu gestartet wurde – das
    aktuelle Programm soll dann enden."""
    from .i18n import tr

    if not is_applicable() or running_from_target():
        return False

    # Schon installiert: neuere Version ersetzt die installierte automatisch (ohne Frage),
    # gleiche oder ältere Version wird einfach normal gestartet.
    if is_installed():
        if not needs_update():
            return False
        try:
            restart(install())
        except Exception as e:  # noqa: BLE001
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.critical(None, tr("linux.title"), tr("linux.failed", msg=e))
            return False
        return True

    # Qt-Widgets erst hier laden: der Auto-Update-Pfad oben braucht sie nicht
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QCheckBox, QMessageBox

    settings = QSettings("SteamCacheFix", "SteamCacheFix")
    if str(settings.value(SETTINGS_KEY, "false")).lower() == "true":
        return False

    text = tr("linux.ask_install", app=APP_NAME, dir=target_dir())
    box = QMessageBox(QMessageBox.Question, tr("linux.title"), text)
    yes = box.addButton(tr("btn.yes"), QMessageBox.YesRole)
    box.addButton(tr("btn.no"), QMessageBox.NoRole)
    dont_ask = QCheckBox(tr("linux.dont_ask"))
    box.setCheckBox(dont_ask)
    box.exec()

    if box.clickedButton() is not yes:
        if dont_ask.isChecked():
            settings.setValue(SETTINGS_KEY, "true")
        return False
    try:
        restart(install())
    except Exception as e:  # noqa: BLE001
        QMessageBox.critical(None, tr("linux.title"), tr("linux.failed", msg=e))
        return False
    return True
