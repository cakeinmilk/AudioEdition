"""Shows the user guide (docs/user-guide.md), which is bundled with the app."""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QTextCursor, QTextDocument
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

from audioedition import APP_NAME, RESOURCES

MAX_IMAGE_WIDTH = 720


def help_dir() -> Path:
    bundled = RESOURCES / "help"  # packaged app (see packaging/audioedition.spec)
    if (bundled / "user-guide.md").exists():
        return bundled
    return Path(__file__).resolve().parents[3] / "docs"  # running from a source checkout


def slug(heading: str) -> str:
    """GitHub-style anchor for a heading, so the guide's contents links work here too."""
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} User Guide")
        self.resize(820, 680)
        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(self._open_link)
        self.browser.setAccessibleName("User guide")
        guide = help_dir() / "user-guide.md"
        if guide.exists():
            self.browser.setSource(
                QUrl.fromLocalFile(str(guide)), QTextDocument.ResourceType.MarkdownResource
            )
            self._shrink_images()
        else:
            self.browser.setMarkdown("The user guide could not be found.")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.browser)
        layout.addWidget(buttons)

    def _shrink_images(self) -> None:
        doc = self.browser.document()
        block = doc.begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                fragment = it.fragment()
                fmt = fragment.charFormat()
                if fmt.isImageFormat():
                    image_fmt = fmt.toImageFormat()
                    image = doc.resource(
                        QTextDocument.ResourceType.ImageResource, QUrl(image_fmt.name())
                    )
                    width = image.width() if hasattr(image, "width") else 0
                    if width > MAX_IMAGE_WIDTH:
                        image_fmt.setWidth(MAX_IMAGE_WIDTH)
                        image_fmt.setHeight(image.height() * MAX_IMAGE_WIDTH / width)
                        cursor = QTextCursor(doc)
                        cursor.setPosition(fragment.position())
                        cursor.setPosition(
                            fragment.position() + fragment.length(), QTextCursor.MoveMode.KeepAnchor
                        )
                        cursor.setCharFormat(image_fmt)
                it += 1
            block = block.next()

    def _open_link(self, url: QUrl) -> None:
        if url.scheme() in ("http", "https", "mailto"):
            QDesktopServices.openUrl(url)
            return
        if url.hasFragment():
            target = url.fragment()
            block = self.browser.document().begin()
            while block.isValid():
                if block.blockFormat().headingLevel() and slug(block.text()) == target:
                    cursor = QTextCursor(block)
                    self.browser.setTextCursor(cursor)
                    bar = self.browser.verticalScrollBar()
                    bar.setValue(bar.maximum())  # put the heading at the top, not the bottom
                    self.browser.ensureCursorVisible()
                    return
                block = block.next()
