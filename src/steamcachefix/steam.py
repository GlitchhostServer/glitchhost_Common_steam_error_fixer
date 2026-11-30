"""Erkennung von Steam-Installation, Bibliotheken und installierten Spielen."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import vdf
from .i18n import tr

# Keine "echten" Spiele: Steamworks Redistributables, Proton, Runtimes
TOOL_APPIDS = {228980}
TOOL_NAME_PREFIXES = (
    "proton",
    "steam linux runtime",
    "steamworks common redistributables",
    "steamworks shared",
)


@dataclass
class Game:
    name: str
    library: Path
    install_dir: Path
    size: int  # Bytes
    appid: int | None = None
    last_updated: datetime | None = None
    has_manifest: bool = True
    is_tool: bool = False
    manifest_path: Path | None = None


def find_steam_roots() -> list[Path]:
    """Mögliche Steam-Installationsordner (existierende, ohne Duplikate)."""
    candidates: list[Path] = []
    if sys.platform == "win32":
        try:
            import winreg

            for hive, sub in (
                (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
            ):
                try:
                    with winreg.OpenKey(hive, sub) as key:
                        for value in ("SteamPath", "InstallPath"):
                            try:
                                candidates.append(Path(winreg.QueryValueEx(key, value)[0]))
                            except OSError:
                                pass
                except OSError:
                    pass
        except ImportError:
            pass
        for env in ("PROGRAMFILES(X86)", "PROGRAMFILES"):
            if os.environ.get(env):
                candidates.append(Path(os.environ[env]) / "Steam")
    else:
        home = Path.home()
        candidates += [
            home / ".local/share/Steam",
            home / ".steam/steam",
            home / ".steam/root",
            home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
            home / "snap/steam/common/.local/share/Steam",
        ]
    seen: set[Path] = set()
    roots: list[Path] = []
    for c in candidates:
        try:
            real = c.resolve()
        except OSError:
            continue
        if real not in seen and (real / "steamapps").is_dir():
            seen.add(real)
            roots.append(real)
    return roots


def find_libraries(roots: list[Path] | None = None) -> list[Path]:
    """Alle Steam-Bibliotheken (Ordner, die ein 'steamapps' enthalten)."""
    roots = find_steam_roots() if roots is None else roots
    libs: list[Path] = []
    seen: set[Path] = set()

    def add(p: Path) -> None:
        try:
            real = p.resolve()
        except OSError:
            return
        if real not in seen and (real / "steamapps").is_dir():
            seen.add(real)
            libs.append(real)

    for root in roots:
        add(root)
        vdf_file = root / "steamapps" / "libraryfolders.vdf"
        if not vdf_file.is_file():
            continue
        try:
            data = vdf.load(vdf_file)
        except (OSError, ValueError):
            continue
        folders = data.get("libraryfolders", data)
        for entry in folders.values():
            if isinstance(entry, dict) and "path" in entry:
                add(Path(entry["path"]))
            elif isinstance(entry, str):  # altes Format: "1" "D:\\Games"
                add(Path(entry))
    return libs


def _dir_size(path: Path) -> int:
    total = 0
    stack = [path]
    while stack:
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(Path(e.path))
                        elif e.is_file(follow_symlinks=False):
                            total += e.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def _is_tool(appid: int | None, name: str) -> bool:
    return (appid in TOOL_APPIDS) or name.lower().startswith(TOOL_NAME_PREFIXES)


def _to_int(value, default=0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def scan_library(library: Path) -> list[Game]:
    steamapps = library / "steamapps"
    common = steamapps / "common"
    games: list[Game] = []
    known_dirs: set[str] = set()

    for manifest in sorted(steamapps.glob("appmanifest_*.acf")):
        try:
            state = vdf.load(manifest).get("AppState", {})
        except (OSError, ValueError):
            continue
        appid = _to_int(state.get("appid"), None)
        installdir = state.get("installdir", "")
        name = state.get("name") or installdir or manifest.stem
        ts = _to_int(state.get("LastUpdated"))
        known_dirs.add(installdir.lower())
        games.append(
            Game(
                name=name,
                library=library,
                install_dir=common / installdir,
                size=_to_int(state.get("SizeOnDisk")),
                appid=appid,
                last_updated=datetime.fromtimestamp(ts) if ts else None,
                has_manifest=True,
                is_tool=_is_tool(appid, name),
                manifest_path=manifest,
            )
        )

    if common.is_dir():
        for d in sorted(common.iterdir()):
            if d.is_dir() and d.name.lower() not in known_dirs:
                games.append(
                    Game(
                        name=d.name,
                        library=library,
                        install_dir=d,
                        size=_dir_size(d),
                        has_manifest=False,
                        is_tool=_is_tool(None, d.name),
                    )
                )
    return games


def scan_all_games() -> list[Game]:
    games: list[Game] = []
    for lib in find_libraries():
        games.extend(scan_library(lib))
    return games


_STEAM_PROCS = {"steam", "steamwebhelper", "steam.exe", "steamwebhelper.exe"}


def is_steam_running() -> bool:
    if sys.platform == "win32":
        import subprocess

        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout.lower()
        return any(f'"{n}"' in out for n in ("steam.exe", "steamwebhelper.exe"))
    for comm in Path("/proc").glob("[0-9]*/comm"):
        try:
            if comm.read_text().strip().lower() in _STEAM_PROCS:
                return True
        except OSError:
            pass
    return False


def _steam_command() -> list[str]:
    """Startbefehl für den Steam-Client (nativ, Flatpak oder Windows-exe)."""
    roots = find_steam_roots()
    if sys.platform == "win32":
        for r in roots:
            if (r / "steam.exe").is_file():
                return [str(r / "steam.exe")]
        return ["steam.exe"]
    if any("com.valvesoftware.Steam" in str(r) for r in roots) and not shutil.which("steam"):
        return ["flatpak", "run", "com.valvesoftware.Steam"]
    return ["steam"]


def clean_env() -> dict:
    """Umgebung für Kindprozesse. Ein PyInstaller-Binary setzt LD_LIBRARY_PATH auf
    seine eigenen Bibliotheken; Steam & Co. würden damit abstürzen."""
    env = os.environ.copy()
    if "LD_LIBRARY_PATH_ORIG" in env:
        env["LD_LIBRARY_PATH"] = env.pop("LD_LIBRARY_PATH_ORIG")
    elif getattr(sys, "frozen", False):
        env.pop("LD_LIBRARY_PATH", None)
    return env


def _spawn(args: list[str]) -> None:
    kwargs = {
        "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
        "stdin": subprocess.DEVNULL, "env": clean_env(),
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = 0x00000008  # DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(args, **kwargs)


def shutdown_steam(timeout: float = 90) -> None:
    """Beendet Steam sauber (-shutdown) und wartet, bis alle Prozesse weg sind."""
    if not is_steam_running():
        return
    _spawn(_steam_command() + ["-shutdown"])
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not is_steam_running():
            time.sleep(1)  # kurz nachwarten, damit Steam alles geschrieben hat
            return
        time.sleep(0.5)
    raise TimeoutError(tr("err.steam_timeout"))


def start_steam(url: str | None = None) -> None:
    _spawn(_steam_command() + ([url] if url else []))


def _write_stub_manifest(path: Path, game: Game) -> None:
    """Minimales Manifest, das Steam der ursprünglichen Library zuordnet;
    Steam ergänzt den Rest beim Verifizieren selbst."""
    installdir = game.install_dir.name.replace('"', "")
    name = game.name.replace('"', "")
    path.write_text(
        '"AppState"\n{\n'
        f'\t"appid"\t\t"{game.appid}"\n'
        '\t"Universe"\t\t"1"\n'
        f'\t"name"\t\t"{name}"\n'
        '\t"StateFlags"\t\t"4"\n'
        f'\t"installdir"\t\t"{installdir}"\n'
        "}\n",
        encoding="utf-8",
    )


def _norm(p: str) -> str:
    return p.replace("\\", "/").lower().rstrip("/")


def find_game_processes(game: Game) -> list:
    """Laufende Prozesse des Spiels (Pfad im Install-Ordner oder SteamLaunch AppId)."""
    import psutil

    base = _norm(str(game.install_dir))
    marker = f"appid={game.appid}" if game.appid is not None else None
    found = []
    for proc in psutil.process_iter(["pid", "name", "exe", "cwd", "cmdline"]):
        if proc.pid == os.getpid():
            continue
        info = proc.info
        if (info["name"] or "").lower() in _STEAM_PROCS:
            continue
        texts = [_norm(info["exe"] or ""), _norm(info["cwd"] or "")]
        cmd = _norm(" ".join(info["cmdline"] or []))
        hit = any(t == base or t.startswith(base + "/") for t in texts) or (base + "/") in cmd
        if not hit and marker and "steamlaunch" in cmd and marker in cmd:
            hit = True
        if hit:
            found.append(proc)
    return found


def close_game(game: Game, progress=lambda msg: None, timeout: float = 15) -> None:
    """Beendet das Spiel: erst freundlich (terminate), dann hart (kill)."""
    import psutil

    procs = find_game_processes(game)
    if not procs:
        return
    progress(tr("prog.closing", name=game.name))
    for p in procs:
        try:
            p.terminate()
        except psutil.Error:
            pass
    _, alive = psutil.wait_procs(procs, timeout=timeout)
    for p in alive:
        try:
            p.kill()
        except psutil.Error:
            pass
    psutil.wait_procs(alive, timeout=5)


def reset_manifest(game: Game, progress=lambda msg: None) -> Path:
    """Spiel schließen -> Steam beenden -> Manifest sichern (.bak) und löschen -> Stub-Manifest in
    derselben Library anlegen -> Steam starten und Verifizierung anstoßen.

    Gibt den Pfad der Sicherung zurück."""
    if game.manifest_path is None or game.appid is None:
        raise ValueError(tr("err.no_manifest"))
    close_game(game, progress)
    progress(tr("prog.stopping_steam"))
    shutdown_steam()
    progress(tr("prog.deleting_manifest"))
    backup = game.manifest_path.with_name(game.manifest_path.name + ".bak")
    game.manifest_path.replace(backup)
    _write_stub_manifest(game.manifest_path, game)
    progress(tr("prog.starting_verify"))
    start_steam(f"steam://validate/{game.appid}")
    return backup


# ---------------------------------------------------------------- Caches
@dataclass
class CacheTarget:
    category: str  # "steam", "game", "gpu", "vulkan"
    path: Path
    size: int = 0


def _gpu_cache_dirs() -> list[Path]:
    if sys.platform == "win32":
        local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        return [
            local / "NVIDIA" / "DXCache",
            local / "NVIDIA" / "GLCache",
            local / "NVIDIA" / "OptixCache",
            local / "AMD" / "DxCache",
            local / "AMD" / "DxcCache",
            local / "AMD" / "GLCache",
            local / "D3DSCache",
            local / "Intel" / "ShaderCache",
        ]
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    home = Path.home()
    dirs = [
        cache / "mesa_shader_cache",
        cache / "mesa_shader_cache_db",
        cache / "nvidia" / "GLCache",
        cache / "nvidia" / "DXCache",
        cache / "AMD" / "DxCache",
        cache / "AMD" / "GLCache",
        home / ".nv" / "GLCache",
    ]
    # Flatpak-Steam hat eigene Cache-Verzeichnisse
    flat = home / ".var/app/com.valvesoftware.Steam/cache"
    dirs += [flat / "mesa_shader_cache", flat / "mesa_shader_cache_db", flat / "nvidia" / "GLCache"]
    return list(dict.fromkeys(dirs))


def _vulkan_cache_dirs() -> list[Path]:
    """Treiberseitige Vulkan-Caches (AMD VkCache/AMDVLK, RADV-Builtin-Shader).
    Der Vulkan-Cache von Mesa und NVIDIA liegt in den Grafikkarten-Ordnern, der
    von Proton (DXVK, VKD3D, Fossilize) im Shader-Cache des Spiels."""
    if sys.platform == "win32":
        local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        return [local / "AMD" / "VkCache", local / "Temp" / "NVIDIA Corporation" / "NV_Cache"]
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    flat = Path.home() / ".var/app/com.valvesoftware.Steam/cache"
    dirs = [cache / "AMD" / "VkCache", flat / "AMD" / "VkCache"]
    for base in (cache, flat):
        dirs += list(base.glob("radv_builtin_shaders*")) if base.is_dir() else []
    return list(dict.fromkeys(dirs))

def _steam_cache_dirs() -> list[Path]:
    dirs: list[Path] = []
    for root in find_steam_roots():
        dirs += [
            root / "appcache" / "httpcache",
            root / "appcache" / "librarycache",
            root / "config" / "htmlcache",
        ]
    if sys.platform == "win32":
        local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        dirs.append(local / "Steam" / "htmlcache")
    return dirs


def cache_targets(game: Game) -> list[CacheTarget]:
    """Existierende Cache-Ordner für Steam, das Spiel und die Grafikkarte."""
    targets = [CacheTarget("steam", p) for p in _steam_cache_dirs()]
    if game.appid is not None:
        # Steams eigener Shader-Cache des Spiels (enthält auch Proton/DXVK-Caches)
        targets.append(CacheTarget("game", game.library / "steamapps" / "shadercache" / str(game.appid)))
    targets += [CacheTarget("gpu", p) for p in _gpu_cache_dirs()]
    targets += [CacheTarget("vulkan", p) for p in _vulkan_cache_dirs()]
    result = []
    for t in targets:
        if t.path.is_dir():
            t.size = _dir_size(t.path)
            result.append(t)
    return result


def _clear_dir(path: Path) -> None:
    """Löscht den Inhalt eines Ordners (Symlinks werden nur entfernt, nie verfolgt)."""
    for entry in path.iterdir():
        try:
            if entry.is_symlink() or entry.is_file():
                entry.unlink()
            else:
                shutil.rmtree(entry, ignore_errors=True)
        except OSError:
            pass


def delete_caches(game: Game, progress=lambda msg: None) -> int:
    """Spiel schließen -> Steam beenden -> Caches leeren -> Steam starten.

    Gibt die freigegebenen Bytes zurück."""
    close_game(game, progress)
    progress(tr("prog.stopping_steam"))
    shutdown_steam()
    freed = 0
    for t in cache_targets(game):
        progress(tr("prog.deleting_cache", category=tr("cat." + t.category), path=t.path))
        freed += t.size
        _clear_dir(t.path)
    progress(tr("prog.starting_steam"))
    start_steam()
    return freed


# ------------------------------------------------------------ Deinstallation
def request_uninstall(game: Game) -> None:
    """Lässt Steam das Spiel deinstallieren (Steam zeigt eigenen Bestätigungsdialog)."""
    if game.appid is None:
        raise ValueError(tr("err.no_manifest"))
    start_steam(f"steam://uninstall/{game.appid}")


def delete_orphan_folder(game: Game, progress=lambda msg: None) -> int:
    """Löscht einen Spielordner ohne Manifest endgültig. Gibt die Größe zurück."""
    target = game.install_dir
    common = (game.library / "steamapps" / "common").resolve()
    if target.is_symlink() or target.resolve().parent != common:
        raise ValueError(tr("err.unsafe_path", path=target))
    close_game(game, progress)
    progress(tr("prog.deleting_folder", path=target))
    size = _dir_size(target)
    shutil.rmtree(target)
    return size


# ------------------------------------------------------------------ Verschieben
def _same_device(a: Path, b: Path) -> bool:
    try:
        return os.stat(a).st_dev == os.stat(b).st_dev
    except OSError:
        return False


def _copy_tree(src: Path, dst: Path, on_bytes) -> None:
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        (dst / rel).mkdir(parents=True, exist_ok=True)
        for d in dirs:
            sp = Path(root) / d
            if sp.is_symlink():
                os.symlink(os.readlink(sp), dst / rel / d)
        for f in files:
            sp, dp = Path(root) / f, dst / rel / f
            if sp.is_symlink():
                os.symlink(os.readlink(sp), dp)
            else:
                shutil.copy2(sp, dp)
                on_bytes(sp.stat().st_size)


def _remove_path(p: Path) -> None:
    if p.is_symlink() or p.is_file():
        p.unlink()
    elif p.exists():
        shutil.rmtree(p)


def _move_plan(game: Game, target_library: Path):
    """(Quell-/Zielpaare, Ziel-Manifest, bereits vorhandene Zielpfade)."""
    if game.manifest_path is None or game.appid is None:
        raise ValueError(tr("err.no_manifest"))
    src_apps = game.library / "steamapps"
    dst_apps = target_library / "steamapps"
    if not dst_apps.is_dir() or target_library.resolve() == game.library.resolve():
        raise ValueError(tr("err.target_invalid", path=target_library))
    parts: list[tuple[Path, Path]] = [
        (game.install_dir, dst_apps / "common" / game.install_dir.name)
    ]
    for sub in ("compatdata", "shadercache"):
        parts.append((src_apps / sub / str(game.appid), dst_apps / sub / str(game.appid)))
    parts = [(s_, d_) for s_, d_ in parts if s_.is_dir() and not s_.is_symlink()]
    dst_manifest = dst_apps / game.manifest_path.name
    conflicts = [d_ for _, d_ in parts if d_.exists() or d_.is_symlink()]
    if dst_manifest.exists():
        conflicts.append(dst_manifest)
    return src_apps, dst_apps, parts, dst_manifest, conflicts


def find_move_conflicts(game: Game, target_library: Path) -> list[tuple[Path, int]]:
    """Schon im Ziel vorhandene Pfade (mit Größe), die ein Verschieben überschreiben würde."""
    *_, conflicts = _move_plan(game, target_library)
    return [
        (c, _dir_size(c) if c.is_dir() and not c.is_symlink() else
         (c.lstat().st_size if c.exists() or c.is_symlink() else 0))
        for c in conflicts
    ]


def move_game(
    game: Game, target_library: Path, progress=lambda msg: None, overwrite: bool = False
) -> Path:
    """Verschiebt ein Spiel samt Manifest, Proton-Prefix und Shader-Cache in eine
    andere Library. Steam wird dafür beendet und danach neu gestartet.

    Zweiphasig: erst alles kopieren/prüfen (Quelle bleibt unangetastet, bei Fehler
    wird das Ziel wieder entfernt), dann umbenennen/löschen."""
    src_apps, dst_apps, parts, dst_manifest, conflicts = _move_plan(game, target_library)
    if conflicts and not overwrite:
        raise ValueError(tr("err.target_exists", path=conflicts[0]))
    freed_by_overwrite = sum(
        _dir_size(c) for c in conflicts if c.is_dir() and not c.is_symlink()
    ) if overwrite else 0

    same_dev = _same_device(src_apps, dst_apps)
    sizes = [] if same_dev else [_dir_size(s_) for s_, _ in parts]
    need = sum(sizes)
    free = shutil.disk_usage(dst_apps).free
    if not same_dev and free + freed_by_overwrite < need * 1.02:
        raise ValueError(tr("err.no_space", free=_fmt(free), need=_fmt(need)))

    close_game(game, progress)
    progress(tr("prog.stopping_steam"))
    shutdown_steam()

    created: list[Path] = []
    try:
        if not same_dev:  # Phase 1: kopieren
            done = 0
            last = 0.0

            def on_bytes(n: int) -> None:
                nonlocal done, last
                done += n
                now = time.monotonic()
                if now - last > 0.7:
                    last = now
                    pct = int(done * 100 / need) if need else 100
                    progress(tr("prog.moving", name=game.name, pct=pct,
                                done=_fmt(done), total=_fmt(need)))

            for s_, d_ in parts:
                d_.parent.mkdir(parents=True, exist_ok=True)
                tmp = d_.with_name(d_.name + ".gcsef_tmp")
                if tmp.exists():
                    shutil.rmtree(tmp)
                created.append(tmp)
                _copy_tree(s_, tmp, on_bytes)
                if _dir_size(tmp) != _dir_size(s_):
                    raise OSError(f"Verification failed: {s_}")
                if d_.exists() or d_.is_symlink():  # vom Nutzer bestätigtes Überschreiben
                    _remove_path(d_)
                tmp.rename(d_)
                created[-1] = d_
            shutil.copy2(game.manifest_path, dst_manifest)
            created.append(dst_manifest)
    except BaseException:
        for c in created:  # Rollback: Quelle ist noch vollständig
            if c.is_dir():
                shutil.rmtree(c, ignore_errors=True)
            elif c.exists():
                c.unlink()
        start_steam()
        raise

    progress(tr("prog.finishing_move"))
    if same_dev:  # Phase 2: umbenennen
        for s_, d_ in parts:
            d_.parent.mkdir(parents=True, exist_ok=True)
            if d_.exists() or d_.is_symlink():  # vom Nutzer bestätigtes Überschreiben
                _remove_path(d_)
            os.replace(s_, d_)
        os.replace(game.manifest_path, dst_manifest)
    else:  # Phase 2: Quelle löschen
        game.manifest_path.unlink()
        for s_, _ in parts:
            shutil.rmtree(s_, ignore_errors=True)
    start_steam()
    return target_library


# ------------------------------------------------------------------ Duplikate
@dataclass
class Removal:
    game: Game       # Eintrag, der gelöscht werden soll (der kleinere)
    size: int        # tatsächliche Größe auf der Platte
    keep: Game       # Eintrag, der bleibt (der größere)
    keep_size: int


def find_duplicates(games: list[Game]) -> list[Removal]:
    """Findet Spiele, die mehrfach in der Liste auftauchen (gleiche AppID, bzw. bei
    Ordnern ohne Manifest gleicher Name). Pro Gruppe bleibt die tatsächlich größere
    Version, alle kleineren werden als Löschkandidaten zurückgegeben."""
    games = [g for g in games if not g.is_tool]
    names: dict[str, int] = {}
    for g in games:
        if g.appid is not None:
            names.setdefault(g.name.lower(), g.appid)
            names.setdefault(g.install_dir.name.lower(), g.appid)
    groups: dict = {}
    for g in games:
        if g.appid is not None:
            key = ("id", g.appid)
        elif g.name.lower() in names:
            key = ("id", names[g.name.lower()])
        else:
            key = ("name", g.name.lower())
        groups.setdefault(key, []).append(g)

    result: list[Removal] = []
    for members in groups.values():
        if len(members) < 2:
            continue
        sized = [
            (_dir_size(g.install_dir) if g.install_dir.is_dir() else 0, g) for g in members
        ]
        sized.sort(key=lambda t: (t[0], t[1].has_manifest), reverse=True)
        keep_size, keep = sized[0]
        for size, g in sized[1:]:
            result.append(Removal(g, size, keep, keep_size))
    result.sort(key=lambda r: r.game.name.lower())
    return result


def _remove_entry(game: Game) -> None:
    steamapps = game.library / "steamapps"
    common = steamapps / "common"
    d = game.install_dir
    if d.is_symlink():
        d.unlink()
    elif d.is_dir() and d.resolve() != common.resolve():
        if d.resolve().parent != common.resolve():
            raise ValueError(tr("err.unsafe_path", path=d))
        shutil.rmtree(d)
    if game.manifest_path is not None and game.manifest_path.exists():
        game.manifest_path.unlink()
    if game.appid is not None:
        sc = steamapps / "shadercache" / str(game.appid)
        if sc.is_dir() and not sc.is_symlink():
            shutil.rmtree(sc, ignore_errors=True)


def cleanup_entries(removals: list[Removal], progress=lambda msg: None) -> int:
    """Läuft ein betroffenes Spiel -> schließen, Steam beenden, die kleineren
    Einträge löschen, Steam starten. Gibt die freigegebenen Bytes zurück."""
    for r in removals:
        close_game(r.game, progress)
    progress(tr("prog.stopping_steam"))
    shutdown_steam()
    freed = 0
    try:
        for r in removals:
            progress(tr("prog.cleanup_entry", name=r.game.name, library=r.game.library))
            _remove_entry(r.game)
            freed += r.size
    finally:
        start_steam()
    return freed


def _fmt(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
