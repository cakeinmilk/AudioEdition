"""The two track lists: source tracks (left) and the running order (right)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QItemSelectionModel, QMimeData, Qt, Signal
from PySide6.QtGui import QColor, QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTreeWidget, QTreeWidgetItem

from audioedition.core.tracks import Track, format_duration, is_audio_file

TRACK_ROLE = Qt.ItemDataRole.UserRole + 1
MIME_TYPE = "application/x-audioedition-tracks"

COL_NUM, COL_NAME, COL_LEN = range(3)
KEEP_SELECTION = QItemSelectionModel.SelectionFlag.NoUpdate


class TrackList(QTreeWidget):
    """A flat, multi-column list of :class:`Track` objects.

    ``numbered`` lists show a position column and support reordering by drag.
    Dragging between two TrackLists emits ``tracks_dropped`` on the target and
    ``tracks_dragged_out`` on the source; the main window decides what that means.
    """

    changed = Signal()
    tracks_dropped = Signal(list, int)  # tracks, insert row (-1 = end)
    files_dropped = Signal(list, int)  # paths from Explorer/Finder, insert row
    folder_dropped = Signal(object)  # a folder from Explorer/Finder (source list only)

    def __init__(self, *, numbered: bool, accessible_name: str, parent=None):
        super().__init__(parent)
        self.numbered = numbered
        self.number_offset = 0
        self.warning_color = QColor("#B45309")
        self.setAccessibleName(accessible_name)
        self.setColumnCount(3)
        self.setHeaderLabels(["#", "Track", "Length"])
        self.setRootIsDecorated(False)
        self.setUniformRowHeights(True)
        self.setAlternatingRowColors(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setColumnHidden(COL_NUM, not numbered)
        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(COL_NUM, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(COL_LEN, QHeaderView.ResizeMode.ResizeToContents)
        self.headerItem().setTextAlignment(COL_LEN, Qt.AlignmentFlag.AlignRight)

    # ----- contents -------------------------------------------------------------------------

    def tracks(self) -> list[Track]:
        return [self.topLevelItem(i).data(0, TRACK_ROLE) for i in range(self.topLevelItemCount())]

    def set_tracks(self, tracks: list[Track]) -> None:
        self.clear()
        self.insert_tracks(0, tracks, select=False)

    def insert_tracks(self, row: int, tracks: list[Track], select: bool = True) -> None:
        if row < 0 or row > self.topLevelItemCount():
            row = self.topLevelItemCount()
        items = [self._make_item(t) for t in tracks]
        self.insertTopLevelItems(row, items)
        if select and items:
            self.clearSelection()
            for item in items:
                item.setSelected(True)
            self.setCurrentItem(items[0], 0, KEEP_SELECTION)
            self.scrollToItem(items[-1])
        self._renumber()
        self.changed.emit()

    def selected_rows(self) -> list[int]:
        return sorted(self.indexOfTopLevelItem(i) for i in self.selectedItems())

    def selected_tracks(self) -> list[Track]:
        return [self.topLevelItem(r).data(0, TRACK_ROLE) for r in self.selected_rows()]

    def current_track(self) -> Track | None:
        item = self.currentItem()
        return item.data(0, TRACK_ROLE) if item else None

    def take_rows(self, rows: list[int]) -> list[Track]:
        taken = []
        for r in sorted(rows, reverse=True):
            taken.append(self.takeTopLevelItem(r).data(0, TRACK_ROLE))
        taken.reverse()
        if rows:
            self._renumber()
            self.changed.emit()
        return taken

    def take_selected(self) -> list[Track]:
        rows = self.selected_rows()
        if not rows:
            return []
        next_row = rows[0]
        taken = self.take_rows(rows)
        if self.topLevelItemCount():
            item = self.topLevelItem(min(next_row, self.topLevelItemCount() - 1))
            self.setCurrentItem(item)
            item.setSelected(True)
        return taken

    # ----- reordering -----------------------------------------------------------------------

    def move_selected(self, where: str) -> None:
        """where: 'up' | 'down' | 'top' | 'bottom'. Keeps the selection."""
        rows = self.selected_rows()
        if not rows:
            return
        tracks = self.tracks()
        chosen = [tracks[r] for r in rows]
        rest = [t for i, t in enumerate(tracks) if i not in set(rows)]
        if where == "top":
            start = 0
        elif where == "bottom":
            start = len(rest)
        elif where == "up":
            start = max(rows[0] - 1, 0)
        elif where == "down":
            start = min(rows[0] + 1, len(rest))
        else:
            raise ValueError(where)
        if where in ("up", "down") and rows != list(range(rows[0], rows[0] + len(rows))):
            # A scattered selection is first gathered together where it starts.
            start = rows[0]
        new_order = rest[:start] + chosen + rest[start:]
        if new_order == tracks:
            return
        self.clear()
        self.insert_tracks(0, new_order, select=False)
        for r in range(start, start + len(chosen)):
            self.topLevelItem(r).setSelected(True)
        self.setCurrentItem(self.topLevelItem(start), 0, KEEP_SELECTION)
        self.scrollToItem(self.topLevelItem(start))

    # ----- drag and drop --------------------------------------------------------------------

    def mimeTypes(self):  # noqa: N802 - Qt override
        return [MIME_TYPE, "text/uri-list"]

    def mimeData(self, items):  # noqa: N802 - Qt override
        data = QMimeData()
        rows = sorted(self.indexOfTopLevelItem(i) for i in items)
        data.setData(MIME_TYPE, ",".join(map(str, rows)).encode())
        return data

    def supportedDropActions(self):  # noqa: N802 - Qt override
        return Qt.DropAction.MoveAction | Qt.DropAction.CopyAction

    def _accepts(self, event) -> bool:
        md = event.mimeData()
        return md.hasFormat(MIME_TYPE) or md.hasUrls()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 - Qt override
        if self._accepts(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 - Qt override
        if not self._accepts(event):
            event.ignore()
            return
        super().dragMoveEvent(event)
        event.acceptProposedAction()

    def _drop_row(self, event: QDropEvent) -> int:
        pos = event.position().toPoint()
        item = self.itemAt(pos)
        if item is None:
            return -1
        row = self.indexOfTopLevelItem(item)
        rect = self.visualItemRect(item)
        return row + 1 if pos.y() > rect.center().y() else row

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 - Qt override
        md = event.mimeData()
        row = self._drop_row(event)
        source = event.source()

        if md.hasFormat(MIME_TYPE) and isinstance(source, TrackList):
            rows = [int(r) for r in bytes(md.data(MIME_TYPE)).decode().split(",") if r]
            if source is self:
                if not self.numbered:
                    event.ignore()
                    return
                self._move_rows_to(rows, row)
            else:
                tracks = [source.topLevelItem(r).data(0, TRACK_ROLE) for r in rows]
                source.take_rows(rows)
                self.tracks_dropped.emit(tracks, row)
            # We have done the move ourselves; tell Qt not to delete anything from the source.
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return

        if md.hasUrls():
            paths = [Path(u.toLocalFile()) for u in md.urls() if u.isLocalFile()]
            folders = [p for p in paths if p.is_dir()]
            if folders and not self.numbered:
                self.folder_dropped.emit(folders[0])
                event.setDropAction(Qt.DropAction.CopyAction)
                event.accept()
                return
            files: list[Path] = []
            for p in paths:
                if p.is_dir():
                    files.extend(sorted(c for c in p.iterdir() if is_audio_file(c)))
                elif is_audio_file(p):
                    files.append(p)
            if files:
                self.files_dropped.emit(files, row)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        event.ignore()

    def _move_rows_to(self, rows: list[int], row: int) -> None:
        tracks = self.tracks()
        if row < 0:
            row = len(tracks)
        chosen = [tracks[r] for r in rows]
        before = sum(1 for r in rows if r < row)
        rest = [t for i, t in enumerate(tracks) if i not in set(rows)]
        start = row - before
        new_order = rest[:start] + chosen + rest[start:]
        if new_order == tracks:
            return
        self.clear()
        self.insert_tracks(0, new_order, select=False)
        for r in range(start, start + len(chosen)):
            self.topLevelItem(r).setSelected(True)

    # ----- rendering ------------------------------------------------------------------------

    def _make_item(self, track: Track) -> QTreeWidgetItem:
        item = QTreeWidgetItem()
        item.setData(0, TRACK_ROLE, track)
        item.setText(COL_NAME, track.filename)
        item.setTextAlignment(COL_LEN, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        tip = [str(track.path)]
        if track.title or track.artist:
            tip.append(" – ".join(x for x in (track.artist, track.title) if x))
        if track.readable:
            item.setText(COL_LEN, format_duration(track.duration))
        else:
            item.setText(COL_LEN, "—")
            item.setForeground(COL_NAME, self.warning_color)
            tip.append(f"Cannot read this file: {track.error}")
        item.setToolTip(COL_NAME, "\n".join(tip))
        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsDragEnabled
        )
        return item

    def _renumber(self) -> None:
        if not self.numbered:
            return
        for i in range(self.topLevelItemCount()):
            self.topLevelItem(i).setText(COL_NUM, f"{i + 1 + self.number_offset:02d}")

    def set_number_offset(self, offset: int) -> None:
        self.number_offset = offset
        self._renumber()
