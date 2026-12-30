"""The AudioEdition main window."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QByteArray, QSettings, QSize, QStandardPaths, Qt, QUrl
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QColor,
    QDesktopServices,
    QIcon,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSpinBox,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from audioedition import APP_NAME, HOMEPAGE, ORG_NAME, RESOURCES, WEBSITE, __version__
from audioedition.core.export import check_export, run_export
from audioedition.core.macfiles import find_mac_files, remove_files
from audioedition.core.running_order import (
    FILE_EXTENSION,
    OPEN_EXTENSIONS,
    load_running_order,
    save_running_order,
)
from audioedition.core.tracks import (
    Track,
    count_in_subfolders,
    format_duration,
    read_track,
    scan_folder,
    total_duration,
)
from audioedition.errors import log_dir, show_error
from audioedition.settings import Settings, save_settings
from audioedition.ui import icons, theme
from audioedition.ui.help_dialog import HelpDialog
from audioedition.ui.player import PlayerBar
from audioedition.ui.settings_dialog import FIRST_TIME, SettingsDialog
from audioedition.ui.track_list import TrackList


def _card(title: str) -> tuple[QFrame, QVBoxLayout, QLabel]:
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(12, 10, 12, 12)
    layout.setSpacing(8)
    label = QLabel(title)
    label.setObjectName("CardTitle")
    return frame, layout, label


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings, qsettings: QSettings | None = None):
        super().__init__()
        self.settings = settings
        self.qsettings = qsettings
        self.source_dir: Path | None = None
        self.include_subfolders = False
        self.folder_tracks: list[Track] = []
        self.opening: Track | None = None
        self.closing: Track | None = None
        self.dirty = False
        self.help_dialog: HelpDialog | None = None
        self.icon_buttons: list[tuple[QToolButton | QPushButton, str]] = []

        self.setWindowTitle(APP_NAME)
        self.resize(1040, 680)
        self.setMinimumSize(760, 480)

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_header())
        root.addWidget(self._build_body(), 1)
        root.addWidget(self._build_footer())
        self.setCentralWidget(central)

        self._build_actions()
        self._build_menus()
        self.apply_theme()
        self._load_pinned()
        self._suggest_next_issue()

        geometry = self._qs().value("window/geometry")
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)

        if settings.last_source_dir and Path(settings.last_source_dir).is_dir():
            self.load_source_folder(Path(settings.last_source_dir))
        self.update_totals()

    def _qs(self) -> QSettings:
        return self.qsettings if self.qsettings is not None else QSettings()

    # ----- layout ---------------------------------------------------------------------------

    def _icon_button(self, name: str, tip: str, slot, text: str = "") -> QToolButton:
        b = QToolButton()
        b.setToolTip(tip)
        b.setAccessibleName(tip)
        if text:
            b.setText(text)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        b.clicked.connect(slot)
        self.icon_buttons.append((b, name))
        return b

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("Header")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 10, 16, 10)

        logo = QLabel()
        icon = QIcon(str(RESOURCES / "logo.svg"))
        logo.setPixmap(icon.pixmap(QSize(40, 40), self.devicePixelRatioF()))
        logo.setAccessibleName(f"{APP_NAME} logo")
        title = QLabel(APP_NAME)
        title.setObjectName("AppTitle")
        subtitle = QLabel("Build a running order and export it, numbered and tagged")
        subtitle.setObjectName("AppSubtitle")
        words = QVBoxLayout()
        words.setSpacing(0)
        words.addWidget(title)
        words.addWidget(subtitle)

        layout.addWidget(logo)
        layout.addSpacing(6)
        layout.addLayout(words)
        layout.addStretch(1)
        layout.addWidget(
            self._icon_button("open", "Open a saved running order", self.open_order, "Open")
        )
        layout.addWidget(
            self._icon_button("save", "Save this running order", self.save_order, "Save")
        )
        layout.addWidget(self._icon_button("settings", "Settings", self.open_settings))
        layout.addWidget(self._icon_button("help", "User guide", self.open_help))
        return header

    def _build_body(self) -> QWidget:
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(16, 16, 16, 8)

        # Source card
        src_card, src_layout, self.source_title = _card("Source tracks")
        row = QHBoxLayout()
        row.addWidget(self.source_title)
        row.addStretch(1)
        row.addWidget(self._icon_button("refresh", "Reload the source folder", self.refresh_source))
        row.addWidget(
            self._icon_button(
                "folder",
                "Choose source folder (Ctrl+O)",
                self.choose_source_folder,
                "Choose folder…",
            )
        )
        src_layout.addLayout(row)
        self.source_path = QLabel("No folder chosen")
        self.source_path.setProperty("class", "muted")
        self.source_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        src_layout.addWidget(self.source_path)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Filter…")
        self.filter.setAccessibleName("Filter source tracks")
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.refresh_source_view)
        src_layout.addWidget(self.filter)
        self.source_list = TrackList(numbered=False, accessible_name="Source tracks")
        self.source_list.itemDoubleClicked.connect(lambda *_: self.add_selected())
        self.source_list.tracks_dropped.connect(lambda *_: self.refresh_source_view())
        self.source_list.files_dropped.connect(self._on_source_files_dropped)
        self.source_list.folder_dropped.connect(self.load_source_folder)
        src_layout.addWidget(self.source_list, 1)

        # Move buttons between the cards
        mid = QWidget()
        mid_layout = QVBoxLayout(mid)
        mid_layout.setContentsMargins(4, 0, 4, 0)
        mid_layout.addStretch(1)
        mid_layout.addWidget(
            self._icon_button("add", "Add to running order (Enter)", self.add_selected)
        )
        mid_layout.addWidget(
            self._icon_button("remove", "Back to source (Delete)", self.remove_selected)
        )
        mid_layout.addStretch(1)

        # Running order card
        ord_card, ord_layout, self.order_title = _card("Running order")
        row = QHBoxLayout()
        row.addWidget(self.order_title)
        row.addStretch(1)
        for name, tip, where in (
            ("top", "Move to top (Ctrl+Shift+Up)", "top"),
            ("up", "Move up (Ctrl+Up)", "up"),
            ("down", "Move down (Ctrl+Down)", "down"),
            ("bottom", "Move to bottom (Ctrl+Shift+Down)", "bottom"),
        ):
            row.addWidget(self._icon_button(name, tip, lambda _=False, w=where: self.move(w)))
        row.addSpacing(8)
        row.addWidget(self._icon_button("clear", "Clear the running order", self.new_order))
        ord_layout.addLayout(row)
        self.pinned_label = QLabel()
        self.pinned_label.setObjectName("PinnedLabel")
        self.pinned_label.setWordWrap(True)
        ord_layout.addWidget(self.pinned_label)
        self.order_list = TrackList(numbered=True, accessible_name="Running order")
        self.order_list.itemDoubleClicked.connect(lambda *_: self.preview())
        self.order_list.changed.connect(self.on_order_changed)
        self.order_list.tracks_dropped.connect(self._on_order_tracks_dropped)
        self.order_list.files_dropped.connect(self._on_order_files_dropped)
        empty_hint = "Drag tracks here, or select them on the left and press Enter"
        self.order_list.setToolTip(empty_hint)
        ord_layout.addWidget(self.order_list, 1)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(src_card)
        splitter.addWidget(mid)
        splitter.addWidget(ord_card)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(2, 1)
        layout.addWidget(splitter, 1)

        self.player = PlayerBar()
        self.player.request_play.connect(self.preview)
        layout.addSpacing(8)
        layout.addWidget(self.player)
        return body

    def _build_footer(self) -> QWidget:
        footer = QFrame()
        footer.setObjectName("Footer")
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(16, 12, 16, 12)

        issue_label = QLabel("Issue:")
        self.issue = QSpinBox()
        self.issue.setRange(0, 999_999)
        self.issue.setSpecialValueText("Not set")  # shown for 0
        self.issue.setAccessibleName("Issue number")
        self._update_issue_prefix()
        self.issue.setMinimumWidth(120)
        self.issue.setValue(self.settings.issue_number)
        self.issue.valueChanged.connect(self._issue_changed)
        issue_label.setBuddy(self.issue)
        layout.addWidget(issue_label)
        layout.addWidget(self.issue)
        layout.addStretch(1)

        totals = QVBoxLayout()
        totals.setSpacing(0)
        self.total_label = QLabel()
        self.total_label.setObjectName("TotalLabel")
        self.total_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.target_label = QLabel()
        self.target_label.setObjectName("TargetLabel")
        self.target_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        totals.addWidget(self.total_label)
        totals.addWidget(self.target_label)
        layout.addLayout(totals)
        layout.addSpacing(16)

        self.export_button = QPushButton("Export tracks…")
        self.export_button.setObjectName("Primary")
        self.export_button.setToolTip(
            "Copy, number and tag the running order into a folder (Ctrl+E)"
        )
        self.export_button.clicked.connect(self.export)
        self.icon_buttons.append((self.export_button, "export"))
        layout.addWidget(self.export_button)
        return footer

    def _action(self, text: str, slot, shortcut=None, role=None) -> QAction:
        a = QAction(text, self)
        a.triggered.connect(slot)
        if shortcut is not None:
            a.setShortcut(QKeySequence(shortcut))
        if role is not None:
            a.setMenuRole(role)
        self.addAction(a)
        return a

    def _build_actions(self) -> None:
        Std = QKeySequence.StandardKey
        Role = QAction.MenuRole
        self.act_folder = self._action("Choose Source Folder…", self.choose_source_folder, Std.Open)
        self.act_refresh = self._action("Reload Source Folder", self.refresh_source, Std.Refresh)
        self.act_new = self._action("New Running Order", self.new_order, Std.New)
        self.act_open = self._action("Open Running Order…", self.open_order, "Ctrl+Shift+O")
        self.act_save = self._action("Save Running Order As…", self.save_order, Std.Save)
        self.act_export = self._action("Export Tracks…", self.export, "Ctrl+E")
        self.act_clean = self._action("Clean Up USB Stick…", self.clean_up_folder)
        self.act_clean.setStatusTip(
            "Remove the hidden files macOS leaves on USB sticks, which some players list as tracks"
        )
        self.act_settings = self._action(
            "Settings…", self.open_settings, "Ctrl+,", Role.PreferencesRole
        )
        self.act_quit = self._action("Quit", self.close, Std.Quit, Role.QuitRole)
        self.act_add = self._action("Add to Running Order", self.add_selected)
        self.act_remove = self._action("Remove from Running Order", self.remove_selected)
        self.act_top = self._action("Move to Top", lambda: self.move("top"), "Ctrl+Shift+Up")
        self.act_up = self._action("Move Up", lambda: self.move("up"), "Ctrl+Up")
        self.act_down = self._action("Move Down", lambda: self.move("down"), "Ctrl+Down")
        self.act_bottom = self._action(
            "Move to Bottom", lambda: self.move("bottom"), "Ctrl+Shift+Down"
        )
        self.act_preview = self._action("Play / Pause Preview", self.player.toggle)
        self.act_stop = self._action("Stop Preview", self.player.stop)
        self.act_help = self._action(f"{APP_NAME} User Guide", self.open_help, Std.HelpContents)
        self.act_logs = self._action("Show Log Files", self.show_logs)
        self.act_about = self._action(f"About {APP_NAME}", self.show_about, None, Role.AboutRole)

        # Keys that only make sense inside a list (so they don't steal typing in text boxes).
        list_keys = {
            self.source_list: [
                (Qt.Key.Key_Space, self.player.toggle),
                (Qt.Key.Key_Return, self.add_selected),
                (Qt.Key.Key_Enter, self.add_selected),
            ],
            self.order_list: [
                (Qt.Key.Key_Space, self.player.toggle),
                (Qt.Key.Key_Return, self.preview),
                (Qt.Key.Key_Enter, self.preview),
                (Qt.Key.Key_Delete, self.remove_selected),
                (Qt.Key.Key_Backspace, self.remove_selected),
            ],
        }
        for lst, keys in list_keys.items():
            for key, slot in keys:
                a = QAction(lst)
                a.setShortcut(QKeySequence(key))
                a.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
                a.triggered.connect(slot)
                lst.addAction(a)

    def _build_menus(self) -> None:
        bar = self.menuBar()
        file_menu = bar.addMenu("&File")
        for a in (
            self.act_folder,
            self.act_refresh,
            None,
            self.act_new,
            self.act_open,
            self.act_save,
            None,
            self.act_export,
            self.act_clean,
            None,
            self.act_settings,
            None,
            self.act_quit,
        ):
            file_menu.addSeparator() if a is None else file_menu.addAction(a)
        track_menu = bar.addMenu("&Tracks")
        for a in (
            self.act_add,
            self.act_remove,
            None,
            self.act_top,
            self.act_up,
            self.act_down,
            self.act_bottom,
            None,
            self.act_preview,
            self.act_stop,
        ):
            track_menu.addSeparator() if a is None else track_menu.addAction(a)
        help_menu = bar.addMenu("&Help")
        help_menu.addAction(self.act_help)
        help_menu.addAction(self.act_logs)
        help_menu.addAction(self.act_about)

    def apply_theme(self) -> None:
        app = QApplication.instance()
        colors = theme.apply_theme(app, self.settings.theme)
        for button, name in self.icon_buttons:
            color = colors.accent_text if button is self.export_button else colors.text
            button.setIcon(icons.icon(name, color))
        self.player.set_icons(
            icons.icon("play", colors.text),
            icons.icon("pause", colors.text),
            icons.icon("stop", colors.text),
        )
        for lst in (self.source_list, self.order_list):
            lst.warning_color = QColor(colors.warning)
        # Re-polish so dynamic properties (e.g. TargetLabel[state]) pick up the new sheet.
        self.target_label.style().unpolish(self.target_label)
        self.target_label.style().polish(self.target_label)

    # ----- source folder --------------------------------------------------------------------

    def choose_source_folder(self) -> None:
        start = str(self.source_dir or self.settings.last_source_dir or Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Choose the folder with your MP3s", start)
        if folder:
            self.load_source_folder(Path(folder))

    def load_source_folder(self, folder: Path, include_subfolders: bool | None = None) -> None:
        """Show the MP3s in ``folder``.

        include_subfolders: None = only this folder, but if it has no MP3s of its own and its
        subfolders do, ask whether to show those.
        """
        ask = include_subfolders is None
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            tracks = scan_folder(folder, include_subfolders=bool(include_subfolders))
            nested = count_in_subfolders(folder) if ask and not tracks else 0
        except Exception as exc:  # noqa: BLE001 - shown to the user
            QApplication.restoreOverrideCursor()
            show_error(f"Could not read the folder:\n{folder}\n\n{exc}")
            return
        QApplication.restoreOverrideCursor()

        if nested:
            answer = QMessageBox.question(
                self,
                APP_NAME,
                f"There are no MP3 files directly in\n{folder}\n\nbut {nested} were found in the "
                "folders inside it. Show those?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if answer == QMessageBox.StandardButton.Yes:
                self.load_source_folder(folder, include_subfolders=True)
                return

        self.folder_tracks = tracks
        self.source_dir = folder
        self.include_subfolders = bool(include_subfolders)
        suffix = "  (including subfolders)" if self.include_subfolders else ""
        if not tracks:
            suffix = "  —  no MP3 files found here"
        self.source_path.setText(f"{folder}{suffix}")
        self.source_path.setToolTip(str(folder))
        self.settings.last_source_dir = str(folder)
        self._save_settings()
        self.refresh_source_view()
        unreadable = sum(not t.readable for t in tracks)
        message = f"Found {len(tracks)} MP3 file{'s' if len(tracks) != 1 else ''}"
        if unreadable:
            message += f" ({unreadable} could not be read: shown in orange)"
        self.statusBar().showMessage(message, 8000)

    def refresh_source(self) -> None:
        if self.source_dir:
            self.load_source_folder(self.source_dir, self.include_subfolders or None)

    def refresh_source_view(self) -> None:
        used = {t.path for t in self.order_list.tracks()}
        needle = self.filter.text().strip().casefold()
        visible = [
            t
            for t in self.folder_tracks
            if t.path not in used and (not needle or needle in t.filename.casefold())
        ]
        self.source_list.set_tracks(visible)
        count = len([t for t in self.folder_tracks if t.path not in used])
        self.source_title.setText(f"Source tracks  ·  {count}")

    def _on_source_files_dropped(self, files: list[Path], _row: int) -> None:
        if files:
            self.load_source_folder(files[0].parent)

    # ----- running order editing ------------------------------------------------------------

    def add_selected(self) -> None:
        tracks = self.source_list.take_selected()
        if tracks:
            self.order_list.insert_tracks(-1, tracks)
            self.refresh_source_view()

    def remove_selected(self) -> None:
        if self.order_list.selectedItems():
            self.order_list.take_selected()
            self.refresh_source_view()

    def move(self, where: str) -> None:
        self.order_list.move_selected(where)
        self.order_list.setFocus()

    def _on_order_tracks_dropped(self, tracks: list[Track], row: int) -> None:
        self.order_list.insert_tracks(row, tracks)
        self.refresh_source_view()

    def _on_order_files_dropped(self, files: list[Path], row: int) -> None:
        used = {t.path for t in self.order_list.tracks()}
        tracks = [read_track(p) for p in files if p not in used]
        if tracks:
            self.order_list.insert_tracks(row, tracks)
            self.refresh_source_view()

    def on_order_changed(self) -> None:
        self.dirty = self.order_list.topLevelItemCount() > 0
        self.update_totals()

    def export_tracks(self) -> list[Track]:
        tracks = self.order_list.tracks()
        return [t for t in (self.opening,) if t] + tracks + [t for t in (self.closing,) if t]

    def update_totals(self) -> None:
        order = self.order_list.tracks()
        tracks = self.export_tracks()
        total = total_duration(tracks)
        self.order_title.setText(f"Running order  ·  {len(order)}")
        self.total_label.setText(f"Total {format_duration(total)}")
        self.total_label.setAccessibleName(f"Total duration {format_duration(total)}")

        target = self.settings.target_seconds
        state = ""
        if target:
            diff = total - target
            if abs(diff) < 1:
                text, state = f"Exactly on target ({format_duration(target)})", "ok"
            elif diff > 0:
                text, state = (
                    f"{format_duration(diff)} over target of {format_duration(target)}",
                    "over",
                )
            else:
                text, state = (
                    f"{format_duration(-diff)} to fill (target {format_duration(target)})",
                    "under",
                )
            self.target_label.setText(text)
        else:
            self.target_label.setText(f"{len(tracks)} track{'s' if len(tracks) != 1 else ''}")
        self.target_label.setProperty("state", state)
        self.target_label.style().unpolish(self.target_label)
        self.target_label.style().polish(self.target_label)

        self.export_button.setEnabled(bool(order))
        self.act_export.setEnabled(bool(order))
        self.setWindowModified(self.dirty)
        self.setWindowTitle(f"{APP_NAME}[*]")

    def _load_pinned(self) -> None:
        def load(path: str) -> Track | None:
            return read_track(Path(path)) if path else None

        self.opening = load(self.settings.opening_track)
        self.closing = load(self.settings.closing_track)
        self.order_list.set_number_offset(1 if self.opening else 0)
        parts = []
        for label, t in (("Opening", self.opening), ("Closing", self.closing)):
            if t:
                state = format_duration(t.duration) if t.readable else "missing!"
                parts.append(f"{label}: {t.filename} ({state})")
        self.pinned_label.setText("   ·   ".join(parts))
        self.pinned_label.setVisible(bool(parts))
        self.update_totals()

    # ----- running order files --------------------------------------------------------------

    def _confirm_discard(self, doing: str) -> bool:
        if not self.dirty:
            return True
        answer = QMessageBox.question(
            self,
            APP_NAME,
            f"The current running order has not been exported or saved.\n\n{doing} anyway?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def new_order(self) -> None:
        if self.order_list.topLevelItemCount() and self._confirm_discard("Clear it"):
            self.order_list.set_tracks([])
            self.dirty = False
            self._suggest_next_issue()
            self.refresh_source_view()
            self.update_totals()

    def save_order(self) -> None:
        tracks = self.order_list.tracks()
        if not tracks:
            QMessageBox.information(self, APP_NAME, "The running order is empty.")
            return
        start = self.settings.last_running_order_dir or str(Path.home())
        name = (self.settings.album or "running-order") + FILE_EXTENSION
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save running order",
            str(Path(start) / name),
            f"{APP_NAME} running order (*{FILE_EXTENSION})",
        )
        if not path:
            return
        if not path.endswith(FILE_EXTENSION):
            path += FILE_EXTENSION
        try:
            save_running_order(path, tracks, self.settings.issue_number, self.settings.album)
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, f"Could not save:\n{exc}")
            return
        self.settings.last_running_order_dir = str(Path(path).parent)
        self._save_settings()
        self.dirty = False
        self.update_totals()
        self.statusBar().showMessage(f"Saved {Path(path).name}", 4000)

    def open_order(self) -> None:
        if not self._confirm_discard("Replace it"):
            return
        start = self.settings.last_running_order_dir or str(Path.home())
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open running order",
            start,
            f"Running orders ({' '.join('*' + e for e in OPEN_EXTENSIONS)})",
        )
        if path:
            self.load_order_file(Path(path))

    def load_order_file(self, path: Path) -> None:
        try:
            tracks, issue = load_running_order(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, APP_NAME, f"Could not open {path.name}:\n{exc}")
            return
        self.order_list.set_tracks(tracks)
        if issue:
            self.issue.setValue(issue)
        self.settings.last_running_order_dir = str(path.parent)
        self._save_settings()
        self.dirty = False
        self.refresh_source_view()
        self.update_totals()
        missing = [t.filename for t in tracks if not t.readable]
        if missing:
            QMessageBox.warning(
                self,
                APP_NAME,
                "Some tracks in this running order could not be found or read "
                "(shown in orange):\n\n" + "\n".join(missing[:10]),
            )

    # ----- export ---------------------------------------------------------------------------

    def export(self) -> None:
        tracks = self.export_tracks()
        if not self.order_list.topLevelItemCount():
            return
        if not self.settings.tags_set_up:
            dialog = SettingsDialog(self.settings, self, intro=FIRST_TIME)
            if not dialog.exec():
                return
            self._apply_settings(dialog.result_settings())
        issue = self.settings.issue_number
        if issue < 1:
            QMessageBox.information(
                self,
                APP_NAME,
                "Enter the issue number at the bottom left before exporting.\n\n"
                "Every track is tagged with an album made from it, for example "
                f"{self.settings.album_for(2866)}.",
            )
            self.issue.setFocus()
            self.issue.selectAll()
            return
        folder = QFileDialog.getExistingDirectory(
            self, "Choose where to export (an empty folder is best)", self._output_start()
        )
        if not folder:
            return
        out = Path(folder)
        self.settings.last_output_dir = folder
        self._save_settings()

        issues = check_export(tracks, out, self.settings.target_seconds)
        errors = [i.message for i in issues if i.level == "error"]
        warnings = [i.message for i in issues if i.level == "warning"]
        if issue <= self.settings.last_exported_issue:
            warnings.insert(
                0,
                f"Issue {self.settings.album} is not after the last issue exported "
                f"({self.settings.album_for(self.settings.last_exported_issue)}).",
            )
        if errors:
            QMessageBox.critical(self, APP_NAME, "Cannot export:\n\n• " + "\n• ".join(errors))
            return
        if warnings:
            answer = QMessageBox.warning(
                self,
                APP_NAME,
                "Please check:\n\n• " + "\n• ".join(warnings) + "\n\nExport anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        self.player.stop()
        dialog = QProgressDialog("Exporting…", "Cancel", 0, len(tracks), self)
        dialog.setWindowTitle(APP_NAME)
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setMinimumDuration(0)

        def progress(done: int, total: int, name: str) -> bool:
            dialog.setValue(done)
            if name:
                dialog.setLabelText(f"Exporting {done + 1} of {total}\n{name}")
            QApplication.processEvents()
            return not dialog.wasCanceled()

        result = run_export(tracks, out, self.settings.tag_rules(), progress)
        dialog.close()
        if result.ok:
            self.settings.last_exported_issue = max(self.settings.last_exported_issue, issue)
            self._save_settings()
        self._show_export_result(result, out)

    def _show_export_result(self, result, out: Path) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        if result.cancelled:
            box.setIcon(QMessageBox.Icon.Warning)
            box.setText(f"Export cancelled after {len(result.exported)} track(s).")
        elif result.failures:
            box.setIcon(QMessageBox.Icon.Warning)
            box.setText(
                f"Exported {len(result.exported)} track(s), but {len(result.failures)} failed:"
            )
            box.setDetailedText("\n".join(f"{p.name}: {e}" for p, e in result.failures))
        else:
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(
                f"Exported {len(result.exported)} track(s) of {self.settings.album} to\n{out}"
            )
        open_btn = box.addButton("Open folder", QMessageBox.ButtonRole.ActionRole)
        new_btn = box.addButton("Start a new running order", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Keep this running order", QMessageBox.ButtonRole.RejectRole)
        if result.ok:
            self.dirty = False
            self.update_totals()
            if self.settings.open_folder_after_export:
                open_folder(out)
        box.exec()
        if box.clickedButton() is open_btn:
            open_folder(out)
        elif box.clickedButton() is new_btn:
            self.order_list.set_tracks([])
            self.dirty = False
            self._suggest_next_issue()
            self.refresh_source()
            self.update_totals()

    def _output_start(self) -> str:
        """Where choosing an output folder starts: the last one used if it is still there (a USB
        stick may have been taken out), otherwise the Documents folder."""
        last = self.settings.last_output_dir
        if last and Path(last).is_dir():
            return last
        return documents_dir()

    def clean_up_folder(self) -> None:
        """Remove macOS hidden files (._*, .DS_Store) from a USB stick or edition folder."""
        folder = QFileDialog.getExistingDirectory(
            self, "Choose the USB stick or the folder with the edition in it", self._output_start()
        )
        if not folder:
            return
        root = Path(folder)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            scan = find_mac_files(root)
        finally:
            QApplication.restoreOverrideCursor()
        if scan.truncated:
            QMessageBox.information(
                self,
                APP_NAME,
                f"{root}\n\nhas too many files to check. Choose the USB stick itself, or the "
                "folder with the edition in it.",
            )
            return
        if not scan.files:
            QMessageBox.information(self, APP_NAME, f"No hidden Mac files found in\n{root}")
            return
        sample = [str(p.relative_to(root)) for p in scan.files[:8]]
        more = f"\n… and {len(scan.files) - 8} more" if len(scan.files) > 8 else ""
        answer = QMessageBox.question(
            self,
            APP_NAME,
            f"Found {len(scan.files)} hidden Mac file(s) in\n{root}\n\n"
            + "\n".join(sample)
            + more
            + "\n\nmacOS makes these. Some MP3 and talking-book players show them as extra tracks "
            "that won't play. Your recordings are not touched. Remove them?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        removed, failures = remove_files(scan.files)
        if failures:
            QMessageBox.warning(
                self,
                APP_NAME,
                f"Removed {len(removed)} file(s), but {len(failures)} could not be removed:\n\n"
                + "\n".join(f"{p.name}: {e}" for p, e in failures[:8]),
            )
        else:
            QMessageBox.information(
                self, APP_NAME, f"Removed {len(removed)} hidden Mac file(s) from\n{root}"
            )

    # ----- misc -----------------------------------------------------------------------------

    def preview(self) -> None:
        lst = self.source_list if self.source_list.hasFocus() else self.order_list
        track = (
            lst.current_track()
            or self.order_list.current_track()
            or self.source_list.current_track()
        )
        if track and track.readable:
            self.player.play(track.path)

    def _issue_changed(self, value: int) -> None:
        if value != self.settings.issue_number:
            self.settings.issue_number = value
            self._save_settings()

    def _suggest_next_issue(self) -> None:
        """Move on to the issue after the last one exported, for a new running order."""
        nxt = self.settings.next_issue
        if nxt and self.settings.issue_number < nxt:
            self.issue.setValue(nxt)

    def _update_issue_prefix(self) -> None:
        prefix = self.settings.album_prefix.lstrip()
        self.issue.setPrefix(prefix)
        self.issue.setToolTip(
            "The issue number of this edition. Every exported track gets the Album tag "
            f"{prefix or 'made from'} this number, e.g. {self.settings.album_for(2866)}."
        )

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec():
            self._apply_settings(dialog.result_settings())

    def _apply_settings(self, settings: Settings) -> None:
        self.settings = replace(settings, tags_set_up=True)
        self._save_settings()
        self.apply_theme()
        self._load_pinned()
        self._update_issue_prefix()
        self.update_totals()

    def open_help(self) -> None:
        if self.help_dialog is None:
            self.help_dialog = HelpDialog(self)
        self.help_dialog.show()
        self.help_dialog.raise_()

    def show_logs(self) -> None:
        open_folder(log_dir())

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            f"About {APP_NAME}",
            f"<h3>{APP_NAME}</h3><p>Version {__version__}</p>"
            f"<p>Builds running orders of MP3 tracks and exports them numbered and tagged.</p>"
            f"<p>Developed by {ORG_NAME}. Free software under the GNU GPL, version 3 or "
            f"later.</p><p><a href='{WEBSITE}'>AudioEdition at Richmond Talking News</a><br>"
            f"<a href='{HOMEPAGE}'>Source code, releases and issues on GitHub</a></p>",
        )

    def _save_settings(self) -> None:
        save_settings(self.settings, self.qsettings)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt override
        if not self._confirm_discard("Quit"):
            event.ignore()
            return
        self.player.stop()
        self._qs().setValue("window/geometry", self.saveGeometry())
        self._save_settings()
        event.accept()


def documents_dir() -> str:
    """The user's Documents folder (wherever Windows or macOS keeps it, e.g. in OneDrive)."""
    return (
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        or str(Path.home())
    )


def open_folder(path: Path) -> None:
    """Show a folder in Explorer / Finder (replaces the Windows-only os.startfile)."""
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
