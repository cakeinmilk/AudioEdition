"""Light and dark themes built on Qt's cross-platform Fusion style."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

ACCENT = "#CF3434"  # the logo red; white text on it has a contrast ratio of about 5:1


@dataclass(frozen=True)
class Colors:
    window: str
    surface: str
    surface_alt: str
    border: str
    text: str
    muted: str
    accent: str
    accent_text: str
    selection: str
    warning: str
    success: str


LIGHT = Colors(
    window="#F4F5F7",
    surface="#FFFFFF",
    surface_alt="#F8F9FB",
    border="#DADDE3",
    text="#1D2129",
    muted="#6B7280",
    accent=ACCENT,
    accent_text="#FFFFFF",
    selection="#FADADA",
    warning="#B45309",
    success="#15803D",
)

DARK = Colors(
    window="#17181C",
    surface="#212227",
    surface_alt="#26282E",
    border="#363840",
    text="#E8E9ED",
    muted="#9CA0AB",
    accent="#F85452",
    accent_text="#1A0A0A",
    selection="#5A2A2A",
    warning="#F59E0B",
    success="#4ADE80",
)


def system_is_dark() -> bool:
    hints = QGuiApplication.styleHints()
    return hints.colorScheme() == Qt.ColorScheme.Dark


def resolve(theme: str) -> Colors:
    if theme == "dark":
        return DARK
    if theme == "light":
        return LIGHT
    return DARK if system_is_dark() else LIGHT


def _palette(c: Colors) -> QPalette:
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: c.window,
        QPalette.ColorRole.WindowText: c.text,
        QPalette.ColorRole.Base: c.surface,
        QPalette.ColorRole.AlternateBase: c.surface_alt,
        QPalette.ColorRole.Text: c.text,
        QPalette.ColorRole.Button: c.surface,
        QPalette.ColorRole.ButtonText: c.text,
        QPalette.ColorRole.Highlight: c.selection,
        QPalette.ColorRole.HighlightedText: c.text,
        QPalette.ColorRole.ToolTipBase: c.surface,
        QPalette.ColorRole.ToolTipText: c.text,
        QPalette.ColorRole.PlaceholderText: c.muted,
        QPalette.ColorRole.Link: c.accent,
        QPalette.ColorRole.Mid: c.border,
    }
    for role, value in roles.items():
        p.setColor(role, QColor(value))
    for role in (
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
        QPalette.ColorRole.WindowText,
    ):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(c.muted))
    return p


def _stylesheet(c: Colors) -> str:
    return f"""
    QWidget {{ font-size: 13px; }}
    QMainWindow, QDialog {{ background: {c.window}; }}
    QToolTip {{ background: {c.surface}; color: {c.text}; border: 1px solid {c.border};
                padding: 4px 6px; border-radius: 4px; }}

    #Header {{ background: {c.surface}; border-bottom: 1px solid {c.border}; }}
    #AppTitle {{ font-size: 18px; font-weight: 600; }}
    #AppSubtitle, .muted {{ color: {c.muted}; }}
    #Card {{ background: {c.surface}; border: 1px solid {c.border}; border-radius: 10px; }}
    #CardTitle {{ font-size: 14px; font-weight: 600; }}
    #Footer {{ background: {c.surface}; border-top: 1px solid {c.border}; }}
    #TotalLabel {{ font-size: 16px; font-weight: 600; }}
    #TargetLabel[state="over"] {{ color: {c.warning}; }}
    #TargetLabel[state="under"] {{ color: {c.muted}; }}
    #TargetLabel[state="ok"] {{ color: {c.success}; }}
    #PinnedLabel {{ color: {c.muted}; font-size: 12px; }}

    QPushButton, QToolButton {{
        background: {c.surface}; border: 1px solid {c.border}; border-radius: 6px;
        padding: 6px 12px; color: {c.text};
    }}
    QToolButton {{ padding: 5px; }}
    QPushButton:hover, QToolButton:hover {{ background: {c.surface_alt}; border-color: {c.muted}; }}
    QPushButton:pressed, QToolButton:pressed {{ background: {c.border}; }}
    QPushButton:disabled, QToolButton:disabled {{ color: {c.muted}; border-color: {c.border}; }}
    QPushButton#Primary {{
        background: {c.accent}; color: {c.accent_text}; border: 1px solid {c.accent};
        font-weight: 600; padding: 8px 20px;
    }}
    QPushButton#Primary:hover {{ background: {c.accent}; border-color: {c.text}; }}
    QPushButton#Primary:disabled {{ background: {c.border}; border-color: {c.border}; color: {c.muted}; }}

    /* Spin boxes and combo boxes are left to Fusion so their arrows keep working. */
    QLineEdit {{
        background: {c.surface}; border: 1px solid {c.border}; border-radius: 6px; padding: 5px 8px;
    }}
    QLineEdit:focus {{ border-color: {c.accent}; }}
    QSpinBox, QComboBox {{ padding: 4px 6px; }}

    QTreeWidget {{
        background: {c.surface}; border: none; outline: 0;
        alternate-background-color: {c.surface_alt};
    }}
    QTreeWidget::item {{ padding: 5px 2px; border: none; }}
    QTreeWidget::item:selected {{ background: {c.selection}; color: {c.text}; }}
    QHeaderView::section {{
        background: {c.surface}; color: {c.muted}; border: none;
        border-bottom: 1px solid {c.border}; padding: 4px 6px; font-weight: 600;
    }}

    QSlider::groove:horizontal {{ height: 4px; background: {c.border}; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {c.accent}; border-radius: 2px; }}
    QSlider::handle:horizontal {{
        background: {c.accent}; width: 12px; height: 12px; margin: -4px 0; border-radius: 6px;
    }}
    QProgressBar {{ border: 1px solid {c.border}; border-radius: 6px; text-align: center; }}
    QProgressBar::chunk {{ background: {c.accent}; border-radius: 5px; }}
    """


def apply_theme(app: QApplication, theme: str) -> Colors:
    colors = resolve(theme)
    app.setStyle("Fusion")
    app.setPalette(_palette(colors))
    app.setStyleSheet(_stylesheet(colors))
    return colors
