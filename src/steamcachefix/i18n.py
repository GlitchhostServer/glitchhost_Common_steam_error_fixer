"""Minimale Übersetzung Deutsch/Englisch ohne externe Abhängigkeiten."""
from __future__ import annotations

LANGUAGES = {"de": "Deutsch", "en": "English"}
_current = "en"

_T: dict[str, dict[str, str]] = {
    "de": {
        "col.name": "Name", "col.appid": "AppID", "col.size": "Größe",
        "col.library": "Library", "col.updated": "Letztes Update", "col.status": "Status",
        "status.no_manifest": "ohne Manifest",
        "ui.search": "Suchen …",
        "ui.cb_orphans": "Ordner ohne Manifest anzeigen",
        "ui.rescan": "Neu einlesen",
        "ui.language": "Sprache:",
        "btn.yes": "Ja", "btn.no": "Nein",
        "scan.running": "Lese Steam-Bibliotheken ein …",
        "scan.none": "Keine Steam-Installation bzw. keine Spiele gefunden.",
        "scan.summary": "{n} Einträge · {size}",
        "menu.manifest_fix": "Manifest fix",
        "menu.delete_caches": "Caches löschen",
        "menu.no_manifest_tip": "Kein Manifest vorhanden",
        "warn.running": "⚠ „{name}“ läuft gerade und wird dafür zuerst geschlossen "
                        "(nicht gespeicherter Fortschritt geht verloren)!\n\n",
        "dlg.manifest.body": "Für „{name}“ (AppID {appid}) wird jetzt:\n\n"
                             "1. Steam beendet (laufende Downloads werden pausiert)\n"
                             "2. das Manifest gesichert (.bak) und gelöscht\n"
                             "3. Steam neu gestartet und die Verifizierung in derselben "
                             "Library ({library}) angestoßen\n\nFortfahren?",
        "dlg.caches.none": "Keine Caches gefunden.",
        "dlg.caches.body": "Steam wird beendet, folgende Caches geleert und Steam neu "
                           "gestartet:\n\n{lines}\n\nGesamt: {total}\n"
                           "Hinweis: Grafikkarten- und Vulkan-Caches gelten für alle Spiele; sie werden "
                           "beim nächsten Start neu aufgebaut (kurzzeitig mehr Ruckler)."
                           "\n\nFortfahren?",
        "done.manifest": "Fertig. Manifest-Sicherung: {backup}",
        "done.caches": "Fertig. {size} Caches gelöscht.",
        "err.title": "Fehler",
        "err.body": "Fehlgeschlagen: {msg}",
        "work.failed": "Aktion fehlgeschlagen",
        "prog.closing": "Schließe „{name}“ …",
        "prog.stopping_steam": "Beende Steam …",
        "prog.deleting_manifest": "Lösche Manifest …",
        "prog.starting_verify": "Starte Steam und Verifizierung …",
        "prog.deleting_cache": "Lösche {category}-Cache: {path}",
        "prog.starting_steam": "Starte Steam …",
        "err.no_manifest": "Spiel hat kein Manifest",
        "err.steam_timeout": "Steam ließ sich nicht beenden",
        "cat.steam": "Steam", "cat.game": "Spiel", "cat.gpu": "Grafikkarte/Vulkan", "cat.vulkan": "Vulkan",
        "filter.all_libraries": "Alle Libraries",
        "menu.move": "Verschieben nach",
        "ui.cleanup": "Library-Duplikate bereinigen",
        "dup.searching": "Suche doppelte Einträge …",
        "dup.none": "Keine doppelten Einträge gefunden.",
        "dup.title": "Doppelte Einträge bereinigen",
        "dup.intro": "Diese Spiele tauchen mehrfach auf. Gelöscht wird jeweils die "
                     "speicherbelegungs-technisch kleinere Version (Spielordner, Manifest "
                     "und Shader-Cache). Wähle ab, was nicht gelöscht werden soll.\n"
                     "Steam wird dafür beendet und danach neu gestartet. Proton-Prefixe "
                     "(compatdata) bleiben unangetastet. Das Löschen kann nicht rückgängig "
                     "gemacht werden.",
        "dup.item": "{name}\n     Löschen:  {del_lib} — {del_size}\n     Behalten: {keep_lib} — {keep_size}",
        "dup.delete_btn": "Ausgewählte löschen",
        "dup.cancel": "Abbrechen",
        "dup.select_all": "Alle",
        "dup.select_none": "Keine",
        "done.cleanup": "Fertig. {n} Einträge bereinigt ({size} freigegeben).",
        "prog.cleanup_entry": "Entferne „{name}“ aus {library} …",
        "linux.title": "Startmenü-Eintrag",
        "linux.ask_install": "Soll „{app}“ installiert und zum Startmenü hinzugefügt "
                             "werden?\n\nDas Programm wird nach {dir} kopiert, ein "
                             "Startmenü-Eintrag mit Logo angelegt und die App danach "
                             "neu gestartet.",
        "linux.dont_ask": "Nicht mehr fragen",
        "linux.failed": "Installation fehlgeschlagen: {msg}",
        "menu.free": "frei",
        "dlg.move.exists": "Im Ziel sind bereits Dateien vorhanden:\n\n{lines}\n\n"
                           "Die vorhandenen Dateien im Ziel LÖSCHEN und durch das Spiel "
                           "ersetzen? Das kann nicht rückgängig gemacht werden.",
        "dlg.move.body": "„{name}“ ({size}) verschieben?\n\nVon: {src}\nNach: {dst} "
                         "({free} frei)\n\nSteam wird beendet, Spieldateien samt Manifest, "
                         "Proton-Prefix und Shader-Cache werden verschoben und Steam neu "
                         "gestartet. Das kann je nach Größe lange dauern.\n\nFortfahren?",
        "done.moved": "„{name}“ wurde nach {dst} verschoben.",
        "prog.moving": "Verschiebe „{name}“: {pct} % ({done} von {total})",
        "prog.finishing_move": "Schließe Verschieben ab …",
        "err.target_exists": "Ziel existiert bereits: {path}",
        "err.no_space": "Nicht genug Platz im Ziel: {free} frei, {need} benötigt",
        "err.target_invalid": "Ungültige Ziel-Library: {path}",
        "menu.uninstall": "Deinstallieren",
        "disk.fmt": "{free} frei von {total} ({pct} % belegt)",
        "disk.tip": "{paths}\nBelegt: {used}\nFrei: {free}\nGesamt: {total}",
        "dlg.uninstall.steam": "„{name}“ ({size}) deinstallieren?\n\nSteam öffnet dafür "
                               "seinen eigenen Bestätigungsdialog, dort wird die "
                               "Deinstallation abgeschlossen.\n\nFortfahren?",
        "dlg.uninstall.folder": "Dieser Ordner hat kein Steam-Manifest und wird "
                                "ENDGÜLTIG gelöscht:\n\n{path} ({size})\n\n"
                                "Das kann nicht rückgängig gemacht werden. Fortfahren?",
        "uninstall.waiting": "Warte auf Bestätigung in Steam …",
        "done.uninstalled": "„{name}“ wurde deinstalliert.",
        "done.folder_deleted": "Fertig. Ordner gelöscht ({size}).",
        "prog.deleting_folder": "Lösche Ordner: {path}",
        "err.unsafe_path": "Ordner liegt nicht in steamapps/common: {path}",
    },
    "en": {
        "col.name": "Name", "col.appid": "AppID", "col.size": "Size",
        "col.library": "Library", "col.updated": "Last update", "col.status": "Status",
        "status.no_manifest": "no manifest",
        "ui.search": "Search …",
        "ui.cb_orphans": "Show folders without manifest",
        "ui.rescan": "Rescan",
        "ui.language": "Language:",
        "btn.yes": "Yes", "btn.no": "No",
        "scan.running": "Reading Steam libraries …",
        "scan.none": "No Steam installation or no games found.",
        "scan.summary": "{n} entries · {size}",
        "menu.manifest_fix": "Manifest fix",
        "menu.delete_caches": "Delete caches",
        "menu.no_manifest_tip": "No manifest available",
        "warn.running": "⚠ “{name}” is currently running and will be closed first "
                        "(unsaved progress will be lost)!\n\n",
        "dlg.manifest.body": "For “{name}” (AppID {appid}) the following will happen:\n\n"
                             "1. Steam is closed (running downloads are paused)\n"
                             "2. the manifest is backed up (.bak) and deleted\n"
                             "3. Steam is restarted and verification is triggered in the "
                             "same library ({library})\n\nContinue?",
        "dlg.caches.none": "No caches found.",
        "dlg.caches.body": "Steam will be closed, the following caches cleared and Steam "
                           "restarted:\n\n{lines}\n\nTotal: {total}\n"
                           "Note: GPU and Vulkan caches apply to all games; they are rebuilt on the "
                           "next launch (slightly more stutter for a while).\n\nContinue?",
        "done.manifest": "Done. Manifest backup: {backup}",
        "done.caches": "Done. {size} of caches deleted.",
        "err.title": "Error",
        "err.body": "Failed: {msg}",
        "work.failed": "Action failed",
        "prog.closing": "Closing “{name}” …",
        "prog.stopping_steam": "Closing Steam …",
        "prog.deleting_manifest": "Deleting manifest …",
        "prog.starting_verify": "Starting Steam and verification …",
        "prog.deleting_cache": "Deleting {category} cache: {path}",
        "prog.starting_steam": "Starting Steam …",
        "err.no_manifest": "Game has no manifest",
        "err.steam_timeout": "Steam could not be closed",
        "cat.steam": "Steam", "cat.game": "Game", "cat.gpu": "GPU/Vulkan", "cat.vulkan": "Vulkan",
        "filter.all_libraries": "All libraries",
        "menu.move": "Move to",
        "ui.cleanup": "Cleanup library duplicates",
        "dup.searching": "Searching for duplicate entries …",
        "dup.none": "No duplicate entries found.",
        "dup.title": "Clean up duplicate entries",
        "dup.intro": "These games appear more than once. In each case the version using "
                     "less disk space is deleted (game folder, manifest and shader cache). "
                     "Untick anything you do not want deleted.\n"
                     "Steam will be closed for this and restarted afterwards. Proton "
                     "prefixes (compatdata) are left untouched. Deleting cannot be undone.",
        "dup.item": "{name}\n     Delete: {del_lib} — {del_size}\n     Keep:   {keep_lib} — {keep_size}",
        "dup.delete_btn": "Delete selected",
        "dup.cancel": "Cancel",
        "dup.select_all": "All",
        "dup.select_none": "None",
        "done.cleanup": "Done. {n} entries cleaned up ({size} freed).",
        "prog.cleanup_entry": "Removing “{name}” from {library} …",
        "linux.title": "Start menu entry",
        "linux.ask_install": "Install “{app}” and add it to the start menu?\n\n"
                             "The program is copied to {dir}, a start menu entry with "
                             "the logo is created and the app is restarted afterwards.",
        "linux.dont_ask": "Don't ask again",
        "linux.failed": "Installation failed: {msg}",
        "menu.free": "free",
        "dlg.move.exists": "Files already exist at the target:\n\n{lines}\n\n"
                           "DELETE the existing files at the target and replace them with "
                           "the game? This cannot be undone.",
        "dlg.move.body": "Move “{name}” ({size})?\n\nFrom: {src}\nTo: {dst} "
                         "({free} free)\n\nSteam will be closed, game files including "
                         "manifest, Proton prefix and shader cache are moved and Steam is "
                         "restarted. This can take a long time depending on the size."
                         "\n\nContinue?",
        "done.moved": "“{name}” was moved to {dst}.",
        "prog.moving": "Moving “{name}”: {pct}% ({done} of {total})",
        "prog.finishing_move": "Finishing move …",
        "err.target_exists": "Target already exists: {path}",
        "err.no_space": "Not enough space on target: {free} free, {need} needed",
        "err.target_invalid": "Invalid target library: {path}",
        "menu.uninstall": "Uninstall",
        "disk.fmt": "{free} free of {total} ({pct}% used)",
        "disk.tip": "{paths}\nUsed: {used}\nFree: {free}\nTotal: {total}",
        "dlg.uninstall.steam": "Uninstall “{name}” ({size})?\n\nSteam will open its own "
                               "confirmation dialog where the uninstall is completed."
                               "\n\nContinue?",
        "dlg.uninstall.folder": "This folder has no Steam manifest and will be deleted "
                                "PERMANENTLY:\n\n{path} ({size})\n\n"
                                "This cannot be undone. Continue?",
        "uninstall.waiting": "Waiting for confirmation in Steam …",
        "done.uninstalled": "“{name}” was uninstalled.",
        "done.folder_deleted": "Done. Folder deleted ({size}).",
        "prog.deleting_folder": "Deleting folder: {path}",
        "err.unsafe_path": "Folder is not inside steamapps/common: {path}",
    },
}


def set_language(lang: str) -> None:
    global _current
    _current = lang if lang in _T else "en"


def get_language() -> str:
    return _current


def tr(key: str, **kw) -> str:
    text = _T[_current].get(key) or _T["en"].get(key) or key
    return text.format(**kw) if kw else text
