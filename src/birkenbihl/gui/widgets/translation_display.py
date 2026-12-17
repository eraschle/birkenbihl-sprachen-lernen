"""Reading view of one sentence: the original as interlinear text, then the natural translation."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.widgets.card import Card
from birkenbihl.gui.widgets.interleaved_grid import InterleavedGridReadOnly
from birkenbihl.models.translation import Sentence


class TranslationDisplay(QWidget):
    """Two cards: decoding (original + word-by-word) and natural translation."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._interleaved_grid = InterleavedGridReadOnly()
        self._natural_label = QLabel()
        self._init_ui()

    def display_sentence(self, sentence: Sentence) -> None:
        self._natural_label.setText(sentence.natural_translation or "Noch keine natürliche Übersetzung")
        self._interleaved_grid.build_grid(sentence)

    def _init_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Spacing.MD)
        layout.addWidget(self._create_decoding_card())
        layout.addWidget(self._create_natural_card())
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _create_decoding_card(self) -> Card:
        card = Card("Dekodierung")
        hint = QLabel("Original mit der Wort-für-Wort-Übersetzung darunter")
        theme.set_role(hint, "small")
        card.add_header_widget(hint)
        card.add_widget(self._interleaved_grid)
        return card

    def _create_natural_card(self) -> Card:
        card = Card("Natürliche Übersetzung")
        self._natural_label.setWordWrap(True)
        self._natural_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        card.add_widget(self._natural_label)
        return card
