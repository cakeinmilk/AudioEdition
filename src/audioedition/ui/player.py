"""A small preview player bar."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QToolButton, QWidget

from audioedition.core.tracks import format_duration

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
except ImportError:  # pragma: no cover - multimedia missing from some Linux installs
    QMediaPlayer = None


class PlayerBar(QWidget):
    """Plays one file at a time. ``request_play`` asks the window which track to play."""

    request_play = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current: Path | None = None
        self._seeking = False

        self.play_button = QToolButton()
        self.play_button.setToolTip("Preview the selected track (Space)")
        self.play_button.setAccessibleName("Play or pause preview")
        self.stop_button = QToolButton()
        self.stop_button.setToolTip("Stop preview")
        self.stop_button.setAccessibleName("Stop preview")
        self.title = QLabel("Nothing playing")
        self.title.setProperty("class", "muted")
        self.title.setMinimumWidth(120)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setAccessibleName("Preview position")
        self.slider.setEnabled(False)
        self.time = QLabel("0:00 / 0:00")
        self.time.setProperty("class", "muted")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.play_button)
        layout.addWidget(self.stop_button)
        layout.addWidget(self.title, 1)
        layout.addWidget(self.slider, 2)
        layout.addWidget(self.time)

        self.player = None
        if QMediaPlayer is not None:
            self.player = QMediaPlayer(self)
            self.audio = QAudioOutput(self)
            self.player.setAudioOutput(self.audio)
            self.player.positionChanged.connect(self._on_position)
            self.player.durationChanged.connect(self._on_duration)
            self.player.playbackStateChanged.connect(self._on_state)
            self.player.errorOccurred.connect(self._on_error)
        else:
            self.title.setText("Audio preview is not available on this computer")
            self.play_button.setEnabled(False)
            self.stop_button.setEnabled(False)

        self.play_button.clicked.connect(self.toggle)
        self.stop_button.clicked.connect(self.stop)
        self.slider.sliderPressed.connect(lambda: setattr(self, "_seeking", True))
        self.slider.sliderReleased.connect(self._seek)
        self.icons: dict[str, object] = {}

    def set_icons(self, play, pause, stop) -> None:
        self.icons = {"play": play, "pause": pause}
        self.stop_button.setIcon(stop)
        self._on_state()

    @property
    def playing(self) -> bool:
        return bool(self.player) and (
            self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        )

    def toggle(self) -> None:
        if not self.player:
            return
        if self.playing:
            self.player.pause()
        elif self.player.playbackState() == QMediaPlayer.PlaybackState.PausedState:
            self.player.play()
        else:
            self.request_play.emit()

    def play(self, path: Path) -> None:
        if not self.player:
            return
        if (
            self.current == path
            and self.player.playbackState() == QMediaPlayer.PlaybackState.PausedState
        ):
            self.player.play()
            return
        self.current = path
        self.title.setText(path.name)
        self.title.setToolTip(str(path))
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()

    def stop(self) -> None:
        if self.player:
            self.player.stop()
            self.player.setSource(QUrl())
        self.current = None
        self.title.setText("Nothing playing")
        self.title.setToolTip("")
        self.slider.setValue(0)
        self.slider.setEnabled(False)
        self.time.setText("0:00 / 0:00")

    def _seek(self) -> None:
        self._seeking = False
        if self.player:
            self.player.setPosition(self.slider.value())

    def _on_position(self, ms: int) -> None:
        if not self._seeking:
            self.slider.setValue(ms)
        self.time.setText(
            f"{format_duration(ms / 1000)} / {format_duration(self.slider.maximum() / 1000)}"
        )

    def _on_duration(self, ms: int) -> None:
        self.slider.setRange(0, ms)
        self.slider.setEnabled(ms > 0)

    def _on_state(self, *_args) -> None:
        if self.icons:
            self.play_button.setIcon(self.icons["pause" if self.playing else "play"])

    def _on_error(self, _error, message: str) -> None:
        self.title.setText(f"Cannot play: {message}")
