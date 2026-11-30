from __future__ import annotations

import os
import shutil

from PySide6.QtCore import (
    QAbstractTableModel, QLocale, QModelIndex, QSettings, QSortFilterProxyModel, Qt,
    QThread, QTimer, Signal,
)
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow,
    QMenu, QMessageBox, QProgressBar, QPushButton, QTableView, QVBoxLayout, QWidget,
    QDialog, QListWidget, QListWidgetItem,
)

from . import APP_NAME, __version__, i18n, steam
from .i18n import tr
from .steam import Game

COLUMN_KEYS = ["col.name", "col.appid", "col.size", "col.library", "col.updated", "col.status"]


def initial_language() -> str:
    saved = QSettings("SteamCacheFix", "SteamCacheFix").value("language")
    if saved in i18n.LANGUAGES:
        return saved
    return "de" if QLocale.system().language() == QLocale.German else "en"


def format_size(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


def status_text(g: Game) -> str:
    parts = []
    if not g.has_manifest:
        parts.append(tr("status.no_manifest"))
    return ", ".join(parts)


class GameModel(QAbstractTableModel):
    def __init__(self) -> None:
        super().__init__()
        self.games: list[Game] = []

    def retranslate(self) -> None:
        self.headerDataChanged.emit(Qt.Horizontal, 0, len(COLUMN_KEYS) - 1)
        if self.games:
            self.dataChanged.emit(
                self.index(0, 5), self.index(len(self.games) - 1, 5), [Qt.DisplayRole]
            )

    def set_games(self, games: list[Game]) -> None:
        self.beginResetModel()
        self.games = games
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.games)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(COLUMN_KEYS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(COLUMN_KEYS[section])

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        g, col = self.games[index.row()], index.column()
        if role == Qt.DisplayRole:
            return [
                g.name,
                "" if g.appid is None else str(g.appid),
                format_size(g.size),
                str(g.library),
                g.last_updated.strftime("%Y-%m-%d %H:%M") if g.last_updated else "",
                status_text(g),
            ][col]
        if role == Qt.UserRole:  # Sortierwert
            return [
                g.name.lower(), g.appid or 0, g.size, str(g.library).lower(),
                g.last_updated.timestamp() if g.last_updated else 0, status_text(g),
            ][col]
        if role == Qt.ToolTipRole:
            return str(g.install_dir)
        if role == Qt.TextAlignmentRole and col in (1, 2):
            return int(Qt.AlignRight | Qt.AlignVCenter)


class FilterProxy(QSortFilterProxyModel):
    def __init__(self) -> None:
        super().__init__()
        self.show_orphans = True
        self.library: str | None = None
        self.setSortRole(Qt.UserRole)
        self.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.setFilterKeyColumn(-1)

    def filterAcceptsRow(self, row, parent) -> bool:
        g: Game = self.sourceModel().games[row]
        if g.is_tool:
            return False
        if not g.has_manifest and not self.show_orphans:
            return False
        if self.library is not None and str(g.library) != self.library:
            return False
        return super().filterAcceptsRow(row, parent)


class ScanThread(QThread):
    done = Signal(list)

    def run(self) -> None:
        self.done.emit(steam.scan_all_games())


class DupThread(QThread):
    done = Signal(list)

    def __init__(self, games: list[Game]) -> None:
        super().__init__()
        self.games = games

    def run(self) -> None:
        self.done.emit(steam.find_duplicates(self.games))


class CleanupDialog(QDialog):
    def __init__(self, parent, removals: list) -> None:
        super().__init__(parent)
        self.removals = removals
        self.setWindowTitle(tr("dup.title"))
        self.resize(760, 520)
        intro = QLabel(tr("dup.intro"))
        intro.setWordWrap(True)
        self.list = QListWidget()
        for r in removals:
            appid = f" (AppID {r.game.appid})" if r.game.appid is not None else ""
            item = QListWidgetItem(tr(
                "dup.item", name=r.game.name + appid,
                del_lib=r.game.library, del_size=format_size(r.size),
                keep_lib=r.keep.library, keep_size=format_size(r.keep_size),
            ))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)
            self.list.addItem(item)
        btn_all = QPushButton(tr("dup.select_all"))
        btn_none = QPushButton(tr("dup.select_none"))
        btn_all.clicked.connect(lambda: self._set_all(Qt.Checked))
        btn_none.clicked.connect(lambda: self._set_all(Qt.Unchecked))
        ok = QPushButton(tr("dup.delete_btn"))
        cancel = QPushButton(tr("dup.cancel"))
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        row = QHBoxLayout()
        row.addWidget(btn_all)
        row.addWidget(btn_none)
        row.addStretch(1)
        row.addWidget(ok)
        row.addWidget(cancel)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.list, 1)
        layout.addLayout(row)

    def _set_all(self, state) -> None:
        for i in range(self.list.count()):
            self.list.item(i).setCheckState(state)

    def selected(self) -> list:
        return [
            r for i, r in enumerate(self.removals)
            if self.list.item(i).checkState() == Qt.Checked
        ]


class FixThread(QThread):
    progress = Signal(str)
    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(self, func, game: Game) -> None:
        super().__init__()
        self.func, self.game = func, game

    def run(self) -> None:
        try:
            self.finished_ok.emit(self.func(self.game, self.progress.emit))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{__version__}" if __version__ != "dev" else f"{APP_NAME} (dev)")
        self.resize(1000, 600)

        self.model = GameModel()
        self.proxy = FilterProxy()
        self.proxy.setSourceModel(self.model)

        self.search = QLineEdit(clearButtonEnabled=True)
        self.search.textChanged.connect(self.proxy.setFilterFixedString)
        self.cb_orphans = QCheckBox(checked=True)
        self.cb_orphans.toggled.connect(self._filters_changed)
        self.lib_filter = QComboBox()
        self.lib_filter.currentIndexChanged.connect(self._filters_changed)
        self.btn = QPushButton()
        self.btn_cleanup = QPushButton()
        self.btn_cleanup.clicked.connect(self.cleanup_duplicates)
        self.btn.clicked.connect(self.refresh)

        top = QHBoxLayout()
        top.addWidget(self.search, 1)
        top.addWidget(self.lib_filter)
        top.addWidget(self.cb_orphans)
        top.addWidget(self.btn)
        top.addWidget(self.btn_cleanup)
        self.lang_label = QLabel()
        self.lang_box = QComboBox()
        for code, name in i18n.LANGUAGES.items():
            self.lang_box.addItem(name, code)
        self.lang_box.setCurrentIndex(self.lang_box.findData(i18n.get_language()))
        self.lang_box.currentIndexChanged.connect(self._language_changed)
        top.addWidget(self.lang_label)
        top.addWidget(self.lang_box)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setEditTriggers(QTableView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.sortByColumn(0, Qt.AscendingOrder)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)

        self.status = QLabel()
        self.disk_layout = QHBoxLayout()
        self.libraries: list = []
        layout = QVBoxLayout()
        layout.addLayout(self.disk_layout)
        layout.addLayout(top)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.status)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.thread_: ScanThread | None = None
        self.fix_thread: FixThread | None = None
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(2000)
        self.poll_timer.timeout.connect(self._poll_uninstall)
        self.poll_game: Game | None = None
        self.poll_count = 0
        self._fill_library_filter()
        self._retranslate_ui()
        self.refresh()

    def _retranslate_ui(self) -> None:
        self.search.setPlaceholderText(tr("ui.search"))
        self.cb_orphans.setText(tr("ui.cb_orphans"))
        self.btn.setText(tr("ui.rescan"))
        self.btn_cleanup.setText(tr("ui.cleanup"))
        self.lang_label.setText(tr("ui.language"))
        self.lib_filter.setItemText(0, tr("filter.all_libraries"))
        self.model.retranslate()
        self._rebuild_disks()

    def _fill_library_filter(self) -> None:
        previous = self.lib_filter.currentData()
        self.lib_filter.blockSignals(True)
        self.lib_filter.clear()
        self.lib_filter.addItem(tr("filter.all_libraries"), None)
        for lib in self.libraries:
            self.lib_filter.addItem(str(lib), str(lib))
        idx = self.lib_filter.findData(previous)
        self.lib_filter.setCurrentIndex(max(idx, 0))
        self.lib_filter.blockSignals(False)
        self.proxy.library = self.lib_filter.currentData()
        self.proxy.invalidateFilter()

    def _rebuild_disks(self) -> None:
        while self.disk_layout.count():
            w = self.disk_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        drives: dict = {}
        for lib in self.libraries:
            try:
                dev = os.stat(lib).st_dev
                usage = shutil.disk_usage(lib)
            except OSError:
                continue
            drives.setdefault(dev, ([], usage))[0].append(str(lib))
        for paths, usage in drives.values():
            frac = usage.used / usage.total if usage.total else 0
            box = QWidget()
            v = QVBoxLayout(box)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(2)
            v.addWidget(QLabel(paths[0] + (f" (+{len(paths) - 1})" if len(paths) > 1 else "")))
            bar = QProgressBar()
            bar.setRange(0, 1000)
            bar.setValue(round(frac * 1000))
            bar.setFormat(tr("disk.fmt", free=format_size(usage.free),
                             total=format_size(usage.total), pct=round(frac * 100)))
            bar.setAlignment(Qt.AlignCenter)
            if frac > 0.9:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #c0392b; }")
            box.setToolTip(tr("disk.tip", paths="\n".join(paths), used=format_size(usage.used),
                              free=format_size(usage.free), total=format_size(usage.total)))
            v.addWidget(bar)
            self.disk_layout.addWidget(box, 1)

    def _language_changed(self) -> None:
        code = self.lang_box.currentData()
        i18n.set_language(code)
        QSettings("SteamCacheFix", "SteamCacheFix").setValue("language", code)
        self._retranslate_ui()
        if not (self.thread_ and self.thread_.isRunning()) and not (
            self.fix_thread and self.fix_thread.isRunning()
        ):
            self._update_status()

    def _ask(self, title: str, text: str) -> bool:
        box = QMessageBox(QMessageBox.Question, title, text, parent=self)
        yes = box.addButton(tr("btn.yes"), QMessageBox.YesRole)
        box.addButton(tr("btn.no"), QMessageBox.NoRole)
        box.exec()
        return box.clickedButton() is yes

    def _context_menu(self, pos) -> None:
        idx = self.table.indexAt(pos)
        if not idx.isValid():
            return
        self.table.selectRow(idx.row())
        game = self.model.games[self.proxy.mapToSource(idx).row()]
        menu = QMenu(self)
        act = menu.addAction(tr("menu.manifest_fix"), lambda: self.manifest_fix(game))
        if game.manifest_path is None:
            act.setEnabled(False)
            act.setToolTip(tr("menu.no_manifest_tip"))
        menu.addAction(tr("menu.delete_caches"), lambda: self.delete_caches(game))
        move = menu.addMenu(tr("menu.move"))
        others = [lib for lib in self.libraries if lib.resolve() != game.library.resolve()]
        move.setEnabled(game.manifest_path is not None and bool(others))
        for lib in others:
            try:
                free = format_size(shutil.disk_usage(lib).free)
            except OSError:
                free = "?"
            move.addAction(f"{lib}  ({free} {tr('menu.free')})", lambda lib=lib: self.move_game(game, lib))
        menu.addSeparator()
        menu.addAction(tr("menu.uninstall"), lambda: self.uninstall(game))
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _warn_running(self, game: Game) -> str:
        return tr("warn.running", name=game.name) if steam.find_game_processes(game) else ""

    def _start_work(self, func, game: Game, done_msg) -> None:
        self.btn.setEnabled(False)
        self.btn_cleanup.setEnabled(False)
        self.fix_thread = FixThread(func, game)
        self.fix_thread.progress.connect(self.status.setText)
        self.fix_thread.finished_ok.connect(lambda r: self._work_done(done_msg(r)))
        self.fix_thread.failed.connect(self._work_failed)
        self.fix_thread.start()

    def _work_done(self, msg: str) -> None:
        self.btn.setEnabled(True)
        self.btn_cleanup.setEnabled(True)
        self.status.setText(msg)
        self.refresh()

    def _work_failed(self, msg: str) -> None:
        self.btn.setEnabled(True)
        self.btn_cleanup.setEnabled(True)
        self.status.setText(tr("work.failed"))
        QMessageBox.critical(self, tr("err.title"), tr("err.body", msg=msg))

    def manifest_fix(self, game: Game) -> None:
        if self.fix_thread and self.fix_thread.isRunning():
            return
        text = self._warn_running(game) + tr(
            "dlg.manifest.body", name=game.name, appid=game.appid, library=game.library
        )
        if not self._ask(tr("menu.manifest_fix"), text):
            return
        self._start_work(
            steam.reset_manifest, game, lambda b: tr("done.manifest", backup=b)
        )

    def delete_caches(self, game: Game) -> None:
        if self.fix_thread and self.fix_thread.isRunning():
            return
        targets = steam.cache_targets(game)
        if not targets:
            QMessageBox.information(
                self, tr("menu.delete_caches"), tr("dlg.caches.none")
            )
            return
        lines = "\n".join(
            f"• {tr('cat.' + t.category)}: {t.path} ({format_size(t.size)})" for t in targets
        )
        text = self._warn_running(game) + tr(
            "dlg.caches.body", lines=lines, total=format_size(sum(t.size for t in targets))
        )
        if not self._ask(tr("menu.delete_caches"), text):
            return
        self._start_work(
            steam.delete_caches, game, lambda n: tr("done.caches", size=format_size(n))
        )

    def move_game(self, game: Game, target) -> None:
        if self.fix_thread and self.fix_thread.isRunning():
            return
        try:
            free = format_size(shutil.disk_usage(target).free)
        except OSError:
            free = "?"
        text = self._warn_running(game) + tr(
            "dlg.move.body", name=game.name, size=format_size(game.size),
            src=game.library, dst=target, free=free,
        )
        if not self._ask(tr("menu.move"), text):
            return
        overwrite = False
        try:
            conflicts = steam.find_move_conflicts(game, target)
        except (OSError, ValueError) as e:
            self._work_failed(str(e))
            return
        if conflicts:
            lines = "\n".join(f"• {p} ({format_size(n)})" for p, n in conflicts)
            if not self._ask(tr("menu.move"), tr("dlg.move.exists", lines=lines)):
                return
            overwrite = True
        self._start_work(
            lambda g, prog: steam.move_game(g, target, prog, overwrite), game,
            lambda dst: tr("done.moved", name=game.name, dst=dst),
        )

    def cleanup_duplicates(self) -> None:
        if (self.fix_thread and self.fix_thread.isRunning()) or (
            self.thread_ and self.thread_.isRunning()
        ):
            return
        self.btn.setEnabled(False)
        self.btn_cleanup.setEnabled(False)
        self.status.setText(tr("dup.searching"))
        self.dup_thread = DupThread(list(self.model.games))
        self.dup_thread.done.connect(self._duplicates_found)
        self.dup_thread.start()

    def _duplicates_found(self, removals: list) -> None:
        self.btn.setEnabled(True)
        self.btn_cleanup.setEnabled(True)
        self._update_status()
        if not removals:
            QMessageBox.information(self, tr("dup.title"), tr("dup.none"))
            return
        dlg = CleanupDialog(self, removals)
        if dlg.exec() != QDialog.Accepted:
            return
        chosen = dlg.selected()
        if not chosen:
            return
        self._start_work(
            lambda _g, prog: steam.cleanup_entries(chosen, prog), None,
            lambda freed: tr("done.cleanup", n=len(chosen), size=format_size(freed)),
        )

    def uninstall(self, game: Game) -> None:
        if self.fix_thread and self.fix_thread.isRunning():
            return
        warn = self._warn_running(game)
        if game.has_manifest and game.appid is not None:
            text = warn + tr("dlg.uninstall.steam", name=game.name, size=format_size(game.size))
            if not self._ask(tr("menu.uninstall"), text):
                return
            try:
                steam.request_uninstall(game)
            except (OSError, ValueError) as e:
                self._work_failed(str(e))
                return
            self.status.setText(tr("uninstall.waiting"))
            self.poll_game, self.poll_count = game, 0
            self.poll_timer.start()
        else:
            text = warn + tr("dlg.uninstall.folder", path=game.install_dir, size=format_size(game.size))
            if not self._ask(tr("menu.uninstall"), text):
                return
            self._start_work(
                steam.delete_orphan_folder, game,
                lambda n: tr("done.folder_deleted", size=format_size(n)),
            )

    def _poll_uninstall(self) -> None:
        game = self.poll_game
        self.poll_count += 1
        if game is None or self.poll_count > 90:  # ~3 Minuten
            self.poll_timer.stop()
            return
        if game.manifest_path is not None and not game.manifest_path.exists():
            self.poll_timer.stop()
            self.status.setText(tr("done.uninstalled", name=game.name))
            self.refresh()

    def _filters_changed(self) -> None:
        self.proxy.show_orphans = self.cb_orphans.isChecked()
        self.proxy.library = self.lib_filter.currentData()
        self.proxy.invalidateFilter()
        self._update_status()

    def refresh(self) -> None:
        if self.thread_ and self.thread_.isRunning():
            return
        self.btn.setEnabled(False)
        self.btn_cleanup.setEnabled(False)
        self.status.setText(tr("scan.running"))
        self.thread_ = ScanThread()
        self.thread_.done.connect(self._scan_done)
        self.thread_.start()

    def _scan_done(self, games: list[Game]) -> None:
        self.model.set_games(games)
        self.libraries = steam.find_libraries()
        self._rebuild_disks()
        self._fill_library_filter()
        self.btn.setEnabled(True)
        self.btn_cleanup.setEnabled(True)
        self._update_status()
        if not games:
            self.status.setText(tr("scan.none"))

    def _update_status(self) -> None:
        shown = self.proxy.rowCount()
        total = sum(
            self.model.games[self.proxy.mapToSource(self.proxy.index(r, 0)).row()].size
            for r in range(shown)
        )
        self.status.setText(tr("scan.summary", n=shown, size=format_size(total)))
