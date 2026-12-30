"""User settings, persisted with QSettings (registry on Windows, a .plist on macOS)."""

from __future__ import annotations

from dataclasses import dataclass, field, fields

from PySide6.QtCore import QSettings

from audioedition.core.tagging import TagRules, album_for_issue, issue_from_album


@dataclass
class Settings:
    issue_number: int = 0  # the edition being built; 0 = not entered yet
    last_exported_issue: int = 0  # the next new running order suggests this + 1
    album_prefix: str = ""  # the Album tag is this followed by the issue number, e.g. RTN2866
    album_artist: str = ""  # written as Album Artist; empty = leave it alone
    keep_artist_keywords: list[str] = field(default_factory=list)
    tags_set_up: bool = False  # the tag settings have been confirmed once (asked before export)
    opening_track: str = ""
    closing_track: str = ""
    target_minutes: int = 0  # 0 = no target
    open_folder_after_export: bool = True
    theme: str = "system"  # system | light | dark
    last_source_dir: str = ""
    last_output_dir: str = ""
    last_running_order_dir: str = ""

    def tag_rules(self) -> TagRules:
        return TagRules(
            album=self.album,
            album_artist=self.album_artist.strip(),
            keep_artist_keywords=tuple(k.strip() for k in self.keep_artist_keywords if k.strip()),
        )

    @property
    def album(self) -> str:
        """The Album tag, e.g. RTN2866 ("" until an issue number is entered)."""
        return self.album_for(self.issue_number)

    def album_for(self, issue: int) -> str:
        return album_for_issue(issue, self.album_prefix) if issue > 0 else ""

    @property
    def next_issue(self) -> int:
        return self.last_exported_issue + 1 if self.last_exported_issue > 0 else 0

    @property
    def target_seconds(self) -> float | None:
        return self.target_minutes * 60.0 if self.target_minutes > 0 else None


def _store(qs: QSettings | None) -> QSettings:
    return qs if qs is not None else QSettings()


def load_settings(qs: QSettings | None = None) -> Settings:
    qs = _store(qs)
    settings = Settings()
    for f in fields(Settings):
        if not qs.contains(f.name):
            continue
        raw = qs.value(f.name)
        default = getattr(settings, f.name)
        try:
            if isinstance(default, bool):
                value = raw if isinstance(raw, bool) else str(raw).lower() in ("true", "1")
            elif isinstance(default, int):
                value = int(raw)
            elif isinstance(default, list):
                if raw is None:
                    value = []
                elif isinstance(raw, str):
                    value = [raw] if raw else []
                else:
                    value = [str(v) for v in raw]
            else:
                value = "" if raw is None else str(raw)
        except (TypeError, ValueError):
            continue
        setattr(settings, f.name, value)
    return settings


# KARDS4 (the 4.0 alphas) stored its settings under this name and always used these tag rules.
KARDS4_STORE = ("RTN", "KARDS4")
KARDS4_TAGS = {"album_prefix": "RTN", "album_artist": "RTN", "keep_artist_keywords": ["BBC"]}


def migrate_from_kards4(qs: QSettings | None = None, old: QSettings | None = None) -> bool:
    """Copy KARDS4's settings across the first time AudioEdition runs. True if anything moved."""
    qs = _store(qs)
    old = old if old is not None else QSettings(*KARDS4_STORE)
    if qs.allKeys() or not old.allKeys():
        return False
    for key in old.allKeys():
        qs.setValue(key, old.value(key))
    for key, value in KARDS4_TAGS.items():
        if not old.contains(key):
            qs.setValue(key, value)
    if not old.contains("issue_number") and old.contains("album"):  # the very first alpha
        qs.setValue("issue_number", issue_from_album(str(old.value("album") or "")) or 0)
    qs.remove("album")
    qs.setValue("tags_set_up", True)
    qs.sync()
    return True


def save_settings(settings: Settings, qs: QSettings | None = None) -> None:
    qs = _store(qs)
    for f in fields(Settings):
        qs.setValue(f.name, getattr(settings, f.name))
    qs.sync()
