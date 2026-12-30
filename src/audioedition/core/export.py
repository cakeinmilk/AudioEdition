"""Planning, checking and running an export."""

from __future__ import annotations

import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from audioedition.core.macfiles import remove_companions
from audioedition.core.naming import numbered_filename
from audioedition.core.tagging import TagRules, apply_tags
from audioedition.core.tracks import Track, format_duration, total_duration


@dataclass(frozen=True)
class ExportItem:
    position: int
    source: Path
    target: Path


@dataclass(frozen=True)
class Issue:
    """A problem found before exporting. Errors block the export; warnings need confirmation."""

    level: str  # "error" | "warning"
    message: str


@dataclass
class ExportResult:
    exported: list[Path] = field(default_factory=list)
    failures: list[tuple[Path, str]] = field(default_factory=list)
    cancelled: bool = False
    mac_files_removed: int = 0  # hidden ._ files macOS wrote beside the exports (see macfiles)

    @property
    def ok(self) -> bool:
        return not self.failures and not self.cancelled


def plan_export(tracks: list[Track], output_dir: Path | str) -> list[ExportItem]:
    output_dir = Path(output_dir)
    return [
        ExportItem(position=i, source=t.path, target=output_dir / numbered_filename(i, t.filename))
        for i, t in enumerate(tracks, start=1)
    ]


def check_export(
    tracks: list[Track],
    output_dir: Path | str,
    target_seconds: float | None = None,
) -> list[Issue]:
    output_dir = Path(output_dir)
    issues: list[Issue] = []

    if not tracks:
        return [Issue("error", "The running order is empty.")]
    if not output_dir.is_dir():
        issues.append(Issue("error", f"The output folder does not exist: {output_dir}"))

    for t in tracks:
        if not t.path.is_file():
            issues.append(Issue("error", f"File is missing: {t.path}"))
        elif not t.readable:
            issues.append(Issue("error", f"Not a readable MP3: {t.filename} ({t.error})"))

    for path, count in Counter(t.path for t in tracks).items():
        if count > 1:
            issues.append(Issue("warning", f"{path.name} is in the running order {count} times."))

    sources = {t.path.resolve() for t in tracks if t.path.exists()}
    plan = plan_export(tracks, output_dir)
    if any(item.target.resolve() in sources for item in plan):
        issues.append(Issue("error", "Exporting would overwrite one of the source files."))

    if output_dir.is_dir():
        existing = [item.target.name for item in plan if item.target.exists()]
        if existing:
            sample = ", ".join(existing[:3]) + (" …" if len(existing) > 3 else "")
            issues.append(
                Issue(
                    "warning",
                    f"{len(existing)} file(s) already exist and will be replaced: {sample}",
                )
            )
        elif any(output_dir.iterdir()):
            issues.append(Issue("warning", "The output folder is not empty."))

    if target_seconds:
        total = total_duration(tracks)
        diff = total - target_seconds
        if abs(diff) >= 1:
            word = "over" if diff > 0 else "under"
            issues.append(
                Issue(
                    "warning",
                    f"Total {format_duration(total)} is {format_duration(abs(diff))} {word} "
                    f"the target of {format_duration(target_seconds)}.",
                )
            )
    return issues


def run_export(
    tracks: list[Track],
    output_dir: Path | str,
    rules: TagRules,
    progress: Callable[[int, int, str], bool] | None = None,
) -> ExportResult:
    """Copy, rename and tag every track.

    ``progress(done, total, filename)`` is called before each file; returning False cancels.
    A failure on one file is recorded and the export carries on with the rest.
    """
    result = ExportResult()
    plan = plan_export(tracks, output_dir)
    for done, item in enumerate(plan):
        if progress and progress(done, len(plan), item.source.name) is False:
            result.cancelled = True
            break
        try:
            shutil.copy2(item.source, item.target)
            apply_tags(item.target, item.position, rules)
        except Exception as exc:  # noqa: BLE001 - reported to the user, never swallowed
            result.failures.append((item.source, f"{type(exc).__name__}: {exc}"))
        else:
            result.exported.append(item.target)
    # On a USB stick, a Mac writes a hidden ._ file beside each export; players list them as tracks.
    result.mac_files_removed = remove_companions(result.exported)
    if progress and not result.cancelled:
        progress(len(plan), len(plan), "")
    return result
