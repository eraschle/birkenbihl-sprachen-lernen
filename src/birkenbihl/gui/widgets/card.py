"""Card: a raised surface with an optional heading, the building block of every page."""

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QVBoxLayout, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing


class Card(QFrame):
    """Content sits in `body`; `add_header_widget()` puts controls on the heading row (trailing side)."""

    def __init__(self, title: str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        theme.set_role(self, "card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(Spacing.LG, Spacing.MD, Spacing.LG, Spacing.LG)
        outer.setSpacing(Spacing.MD)
        self._header = QHBoxLayout()
        self._header.setSpacing(Spacing.SM)
        self._title = QLabel(title or "")
        theme.set_role(self._title, "heading")
        self._header.addWidget(self._title)
        self._header.addStretch()
        if title is not None:
            outer.addLayout(self._header)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(Spacing.SM)
        outer.addLayout(self.body, stretch=1)

    def add_header_widget(self, widget: QWidget) -> None:
        self._header.addWidget(widget)

    def set_title(self, title: str) -> None:
        self._title.setText(title)

    def add_widget(self, widget: QWidget, stretch: int = 0) -> None:
        self.body.addWidget(widget, stretch)

    def add_layout(self, layout: QLayout) -> None:
        self.body.addLayout(layout)
