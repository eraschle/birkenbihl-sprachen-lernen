"""One column of the alignment editor: a source word with the target words assigned to it."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.widgets.word_tag import WordTag


class GridColumn(QFrame):
    """A drop target for word tags.

    Layout:
        Source word                (dominant)
        [prüfen]  [✓ Stimmt]       flagged: badge and confirm button
        [◀ verbinden] [verbinden ▶] empty: share the neighbour's target words
        [✂ trennen]                joined: one column per source word again
        Hier ablegen               drop zone, visible while a drag is running
        Tag, Tag                   target words

    The column's `state` property ("normal", "flagged", "error") drives its border in the stylesheet.
    """

    word_dropped = Signal(int)  # target index of the dropped word
    confirm_requested = Signal()
    join_requested = Signal(int)  # -1: join with the column on the left, +1: on the right
    split_requested = Signal()

    def __init__(self, source_word: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._source_word = source_word
        self._tags: list[WordTag] = []
        self._badge = self._create_badge()
        self._confirm_button = self._create_button("✓ Stimmt", "KI-Vorschlag geprüft und korrekt")
        self._confirm_button.clicked.connect(self.confirm_requested.emit)
        self._join_left_button = self._create_join_button("◀ verbinden", -1)
        self._join_right_button = self._create_join_button("verbinden ▶", +1)
        self._split_button = self._create_button("✂ trennen", "Jedes Wort wieder in eine eigene Spalte")
        self._split_button.clicked.connect(self.split_requested.emit)
        self._drop_zone = self._create_drop_zone()
        self._init_ui()

    def _init_ui(self) -> None:
        self.setObjectName(theme.GRID_COLUMN_OBJECT_NAME)
        self.setAcceptDrops(True)
        self.setProperty("state", "normal")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Spacing.SM, Spacing.SM, Spacing.SM, Spacing.SM)
        layout.setSpacing(Spacing.XS)
        layout.addWidget(self._create_header())
        review_row = QHBoxLayout()
        review_row.setSpacing(Spacing.XS)
        review_row.addWidget(self._badge)
        review_row.addWidget(self._confirm_button)
        review_row.addStretch()
        layout.addLayout(review_row)
        join_row = QHBoxLayout()
        join_row.setSpacing(Spacing.XS)
        join_row.addWidget(self._join_left_button)
        join_row.addWidget(self._join_right_button)
        layout.addLayout(join_row)
        layout.addWidget(self._split_button)
        layout.addWidget(self._drop_zone)
        layout.addStretch()

    def _create_header(self) -> QLabel:
        label = QLabel(self._source_word)
        theme.set_role(label, "sourceWord")
        return label

    def _create_badge(self) -> QLabel:
        badge = QLabel("prüfen")
        theme.set_role(badge, "badge")
        badge.setProperty("tone", "warning")
        badge.setToolTip("Bitte prüfen: KI-Vorschlag war unsicher")
        badge.hide()
        return badge

    def _create_button(self, text: str, tooltip: str) -> QPushButton:
        button = QPushButton(text)
        button.setToolTip(tooltip)
        theme.set_role(button, "quiet")
        button.hide()
        return button

    def _create_join_button(self, text: str, direction: int) -> QPushButton:
        side = "linken" if direction < 0 else "rechten"
        button = self._create_button(
            text, f"Mit dem {side} Wort verbinden (mehrere Wörter teilen sich die Übersetzung, z. B. estación de tren)"
        )
        button.clicked.connect(lambda: self.join_requested.emit(direction))
        return button

    def _create_drop_zone(self) -> QLabel:
        label = QLabel("hier ablegen")
        theme.set_role(label, "dropZone")
        label.setFixedHeight(28)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.hide()
        return label

    def add_tag(self, tag: WordTag) -> None:
        self._tags.append(tag)
        layout = self.layout()
        if layout:
            layout.addWidget(tag)

    def get_tags(self) -> list[WordTag]:
        return self._tags.copy()

    def is_empty(self) -> bool:
        return not self._tags

    def set_drop_zone_visible(self, visible: bool) -> None:
        self._drop_zone.setVisible(visible)

    def set_highlighted(self, highlighted: bool) -> None:
        theme.set_state(self, "highlighted", highlighted)
        theme.set_state(self._drop_zone, "highlighted", highlighted)

    def set_state(self, error: bool, flagged: bool) -> None:
        """Mark the column as error (no target word) or flagged (needs review); error wins."""
        state = "error" if error else "flagged" if flagged else "normal"
        theme.set_state(self, "state", state)
        needs_review = flagged and not error
        self._badge.setVisible(needs_review)
        self._confirm_button.setVisible(needs_review)
        self.setToolTip("Dieses Wort hat noch keine Übersetzung" if error else "")

    def state(self) -> str:
        return str(self.property("state"))

    def set_join_controls(self, join_left: bool, join_right: bool, split: bool) -> None:
        self._join_left_button.setVisible(join_left)
        self._join_right_button.setVisible(join_right)
        self._split_button.setVisible(split)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()
            self.set_highlighted(True)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.set_highlighted(False)

    def dropEvent(self, event: QDropEvent) -> None:
        self.word_dropped.emit(int(event.mimeData().text()))
        self.set_highlighted(False)
        event.acceptProposedAction()
