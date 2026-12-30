"""The Settings window."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from audioedition.core.tagging import album_for_issue
from audioedition.settings import Settings

THEMES = [("system", "Match my computer"), ("light", "Light"), ("dark", "Dark")]


class _FilePicker(QWidget):
    def __init__(self, path: str, accessible_name: str, parent=None):
        super().__init__(parent)
        self.edit = QLineEdit(path)
        self.edit.setPlaceholderText("None")
        self.edit.setAccessibleName(accessible_name)
        browse = QPushButton("Choose…")
        clear = QPushButton("Clear")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit, 1)
        layout.addWidget(browse)
        layout.addWidget(clear)
        browse.clicked.connect(self._browse)
        clear.clicked.connect(self.edit.clear)

    def _browse(self) -> None:
        start = str(Path(self.edit.text()).parent) if self.edit.text() else ""
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose an MP3", start, "MP3 files (*.mp3 *.MP3)"
        )
        if path:
            self.edit.setText(path)

    def value(self) -> str:
        return self.edit.text().strip()


FIRST_TIME = (
    "Before your first export, choose how the exported tracks are tagged. "
    "You only need to do this once; you can change it later in Settings."
)


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None, *, intro: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(560)
        self._settings = settings

        # Tags
        self.album_prefix = QLineEdit(settings.album_prefix)
        self.album_prefix.setAccessibleName("Album prefix")
        self.album_prefix.setPlaceholderText("e.g. RTN")
        self.album_preview = QLabel()
        self.album_preview.setProperty("class", "muted")
        self.album_artist = QLineEdit(settings.album_artist)
        self.album_artist.setAccessibleName("Album artist")
        self.album_artist.setPlaceholderText("Leave the album artist as it is")
        self.keywords = QLineEdit(", ".join(settings.keep_artist_keywords))
        self.keywords.setAccessibleName("Leave album artist alone when artist contains")
        self.keywords.setPlaceholderText("e.g. BBC")
        tags = QGroupBox("Tags written on export")
        tf = QFormLayout(tags)
        tf.addRow("Album prefix:", self.album_prefix)
        tf.addRow("", self.album_preview)
        tf.addRow("Album artist:", self.album_artist)
        tf.addRow("…except when artist contains:", self.keywords)
        hint = QLabel(
            "The issue number is set at the bottom of the main window.\n"
            "Separate artist words with commas; capital letters don't matter."
        )
        hint.setProperty("class", "muted")
        hint.setWordWrap(True)
        tf.addRow("", hint)
        self.album_prefix.textChanged.connect(self._update_preview)
        self._update_preview()

        # Running order
        self.opening = _FilePicker(settings.opening_track, "Opening track")
        self.closing = _FilePicker(settings.closing_track, "Closing track")
        self.target = QSpinBox()
        self.target.setRange(0, 600)
        self.target.setSuffix(" min")
        self.target.setSpecialValueText("No target")
        self.target.setValue(settings.target_minutes)
        self.target.setAccessibleName("Target duration in minutes")
        order = QGroupBox("Every running order")
        of = QFormLayout(order)
        of.addRow("Opening track:", self.opening)
        of.addRow("Closing track:", self.closing)
        of.addRow("Target length:", self.target)

        # General
        self.theme = QComboBox()
        for key, label in THEMES:
            self.theme.addItem(label, key)
        self.theme.setCurrentIndex(max(0, self.theme.findData(settings.theme)))
        self.open_after = QCheckBox("Open the output folder after exporting")
        self.open_after.setChecked(settings.open_folder_after_export)
        general = QGroupBox("General")
        gf = QFormLayout(general)
        gf.addRow("Appearance:", self.theme)
        gf.addRow("", self.open_after)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.RestoreDefaults
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(
            self._restore_defaults
        )

        layout = QVBoxLayout(self)
        if intro:
            intro_label = QLabel(intro)
            intro_label.setWordWrap(True)
            layout.addWidget(intro_label)
            self.album_prefix.setFocus()
        layout.addWidget(tags)
        layout.addWidget(order)
        layout.addWidget(general)
        layout.addWidget(buttons)

    def _update_preview(self) -> None:
        issue = self._settings.issue_number if self._settings.issue_number > 0 else 2866
        album = album_for_issue(issue, self.album_prefix.text())
        self.album_preview.setText(f"Issue {issue} will be tagged with the album “{album}”")

    def _restore_defaults(self) -> None:
        """Reset everything except the tags, which describe how your group works."""
        d = Settings()
        self.opening.edit.clear()
        self.closing.edit.clear()
        self.target.setValue(d.target_minutes)
        self.theme.setCurrentIndex(0)
        self.open_after.setChecked(d.open_folder_after_export)

    def result_settings(self) -> Settings:
        return replace(
            self._settings,
            album_prefix=self.album_prefix.text().lstrip(),
            album_artist=self.album_artist.text().strip(),
            keep_artist_keywords=[k.strip() for k in self.keywords.text().split(",") if k.strip()],
            opening_track=self.opening.value(),
            closing_track=self.closing.value(),
            target_minutes=self.target.value(),
            theme=self.theme.currentData(),
            open_folder_after_export=self.open_after.isChecked(),
        )
