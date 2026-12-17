"""Applies the design system: Fusion style, a light or dark QPalette and the generated stylesheet.

The appearance comes from the settings ("auto" follows the desktop's colour scheme and changes with it).
"""

from typing import Literal

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QWidget

from birkenbihl.gui.styles.stylesheet import build_stylesheet
from birkenbihl.gui.styles.tokens import DARK, LIGHT, SchemeColors

Appearance = Literal["auto", "light", "dark"]

# Widgets are styled by object name (see stylesheet.py)
GRID_COLUMN_OBJECT_NAME = "gridColumn"
UNASSIGNED_POOL_OBJECT_NAME = "unassignedPool"
SIDEBAR_OBJECT_NAME = "sidebar"
DOCUMENT_LIST_OBJECT_NAME = "documentList"
AUDIO_BAR_OBJECT_NAME = "audioBar"
TOAST_OBJECT_NAME = "toast"


def set_state(widget: QWidget, name: str, value: object) -> None:
    """Set a dynamic property the stylesheet selects on and repolish the widget so the new style shows."""
    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def set_role(widget: QWidget, role: str) -> None:
    """Give a widget its stylesheet role ("card", "title", "primary", ...)."""
    widget.setProperty("role", role)


def build_palette(colors: SchemeColors) -> QPalette:
    """QPalette for the parts Fusion draws itself (frames, dialogs, menus, disabled text)."""
    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: colors.window,
        QPalette.ColorRole.WindowText: colors.text,
        QPalette.ColorRole.Base: colors.card,
        QPalette.ColorRole.AlternateBase: colors.sidebar,
        QPalette.ColorRole.Text: colors.text,
        QPalette.ColorRole.Button: colors.card,
        QPalette.ColorRole.ButtonText: colors.text,
        QPalette.ColorRole.ToolTipBase: colors.text,
        QPalette.ColorRole.ToolTipText: colors.window,
        QPalette.ColorRole.Highlight: colors.accent,
        QPalette.ColorRole.HighlightedText: colors.accent_text,
        QPalette.ColorRole.Link: colors.accent,
        QPalette.ColorRole.PlaceholderText: colors.text_muted,
        QPalette.ColorRole.Mid: colors.border,
        QPalette.ColorRole.Dark: colors.border,
        QPalette.ColorRole.Light: colors.card_hover,
    }
    for role, value in roles.items():
        palette.setColor(role, QColor(value))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(colors.text_muted))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(colors.text_muted))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(colors.text_muted))
    return palette


class ThemeManager(QObject):
    """Owns the application's appearance and re-applies it when the desktop scheme changes."""

    colors_changed = Signal(object)  # SchemeColors

    def __init__(self, app: QApplication):
        super().__init__(app)
        self._app = app
        self._appearance: Appearance = "auto"
        self._colors: SchemeColors = LIGHT
        app.setStyle("Fusion")
        app.styleHints().colorSchemeChanged.connect(self._on_system_scheme_changed)

    @property
    def colors(self) -> SchemeColors:
        return self._colors

    @property
    def appearance(self) -> Appearance:
        return self._appearance

    def apply(self, appearance: Appearance) -> None:
        """Switch to the given appearance; "auto" follows the desktop."""
        self._appearance = appearance
        self._colors = self._resolve_colors()
        self._app.setPalette(build_palette(self._colors))
        self._app.setStyleSheet(build_stylesheet(self._colors))
        self.colors_changed.emit(self._colors)

    def _resolve_colors(self) -> SchemeColors:
        if self._appearance == "dark":
            return DARK
        if self._appearance == "light":
            return LIGHT
        is_dark = self._app.styleHints().colorScheme() == Qt.ColorScheme.Dark
        return DARK if is_dark else LIGHT

    def _on_system_scheme_changed(self) -> None:
        if self._appearance == "auto":
            self.apply("auto")
