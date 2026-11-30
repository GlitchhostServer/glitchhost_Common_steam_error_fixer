# Glitchhost Common Steam Error Fixer v{{VERSION}}

**Deutsch** · [English](#english)

Zeigt alle installierten Steam-Spiele aller Bibliotheken an und behebt häufige Steam-Fehler per Rechtsklick.

> **Disclaimer:**
> Wir übernehmen keine Haftung für beschädigte Daten und/oder Spielstände. Wir haben dieses Tool nach bestem Gewissen erstellt, um gängige Probleme, die mit Steam auftreten können, auch ohne tiefgreifendes Wissen über Betriebssysteme und Steam beheben zu können. So kann es Gamern schnell aus der Patsche helfen, ohne dass sie dafür lange nach Fehlerlösungen suchen müssen.

## Downloads

| System | Datei |
|---|---|
| Windows | `Glitchhost-Common-Steam-Error-Fixer-Windows-{{VERSION}}.exe` |
| Linux | `Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.tar.gz` |

## Installation

**Windows:** `.exe` herunterladen und starten. Eine Installation ist nicht nötig. Windows SmartScreen kann eine Warnung zeigen, weil das Programm nicht signiert ist: *Weitere Informationen → Trotzdem ausführen*.

**Linux:**
```bash
tar -xzf Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.tar.gz
./Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.bin
```
Beim ersten Start fragt das Programm, ob es ins **Startmenü** installiert werden soll. Wird später eine neuere Version gestartet, ersetzt sie die installierte automatisch. Entfernen: `./Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.bin --uninstall-linux`

## Funktionen

- **Spieleliste** aller Steam-Bibliotheken (inkl. Ordner ohne Manifest), mit Suche, Library-Filter und Belegung der Laufwerke
- **Manifest fix:** Steam beenden → Manifest sichern (`.bak`) und löschen → Steam starten und verifizieren
- **Caches löschen:** Steam-, Spiel-, Grafikkarten- und Vulkan-Shader-Caches
- **Verschieben** eines Spiels in eine andere Library (inkl. Proton-Prefix, Steam erkennt es danach automatisch)
- **Deinstallieren**
- **Library-Duplikate bereinigen:** doppelte Einträge finden, die kleinere Version löschen
- Deutsch und Englisch (Systemsprache, umschaltbar)

## Wichtig

- Die Aktionen **beenden Steam** (und ein laufendes Spiel) und starten Steam danach neu. Nicht gespeicherter Spielfortschritt geht verloren; vor jeder Aktion kommt eine Rückfrage.
- Gelöschte Dateien (Spielordner, Caches, doppelte Einträge) sind **nicht wiederherstellbar**. Nur Manifeste werden vorher als `.bak` gesichert.
- Proton-Prefixe (`compatdata`, mit Spielständen) werden beim Bereinigen von Duplikaten nicht angefasst.
- Unter Windows wird Steam über die Registry gefunden; dieser Teil ist weniger getestet als die Linux-Version.

---

<a id="english"></a>

# English

Lists all installed Steam games across all libraries and fixes common Steam errors via right-click.

> **Disclaimer:**
> We accept no liability for damaged data and/or save games. We created this tool in good faith to help fix common problems that can occur with Steam without in-depth knowledge of operating systems and Steam. This way it can quickly help gamers out of a jam, without having to spend a long time searching for solutions.

## Downloads

| System | File |
|---|---|
| Windows | `Glitchhost-Common-Steam-Error-Fixer-Windows-{{VERSION}}.exe` |
| Linux | `Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.tar.gz` |

## Installation

**Windows:** download and run the `.exe`, no installation needed. Windows SmartScreen may warn because the program is not signed: *More info → Run anyway*.

**Linux:**
```bash
tar -xzf Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.tar.gz
./Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.bin
```
On first launch the program asks whether to install itself into the **start menu**. Launching a newer version later replaces the installed one automatically. To remove: `./Glitchhost-Common-Steam-Error-Fixer-Linux-{{VERSION}}.bin --uninstall-linux`

## Features

- **Game list** of all Steam libraries (including folders without manifest), with search, library filter and drive usage
- **Manifest fix:** close Steam → back up (`.bak`) and delete the manifest → start Steam and verify
- **Delete caches:** Steam, game, GPU and Vulkan shader caches
- **Move** a game to another library (including its Proton prefix; Steam picks it up automatically)
- **Uninstall**
- **Cleanup library duplicates:** find duplicate entries and delete the smaller version
- German and English (system language, switchable)

## Important

- Actions **close Steam** (and a running game) and restart Steam afterwards. Unsaved game progress is lost; every action asks for confirmation first.
- Deleted files (game folders, caches, duplicate entries) **cannot be restored**. Only manifests are backed up as `.bak` beforehand.
- Proton prefixes (`compatdata`, containing save games) are not touched when cleaning up duplicates.
- On Windows, Steam is found via the registry; this part is less tested than the Linux version.
