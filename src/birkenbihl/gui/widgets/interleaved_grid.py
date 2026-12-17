"""Read-only interlinear text: the original with its decoding under each word, wrapping like a paragraph."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.widgets.flow_layout import FlowLayout
from birkenbihl.models.translation import Sentence, WordAlignment


class WordBlock(QWidget):
    """Source word on top, its target words beneath in muted type; flagged alignments get a warning tone."""

    def __init__(self, source: str, targets: list[str], flagged: bool, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        source_label = QLabel(source)
        theme.set_role(source_label, "sourceWord")
        layout.addWidget(source_label)
        target_label = QLabel(" ".join(targets) if targets else "–")
        theme.set_role(target_label, "targetWord")
        if flagged:
            target_label.setProperty("tone", "warning")
            target_label.setToolTip("KI-Vorschlag war unsicher, bitte im Bearbeiten-Modus prüfen")
        layout.addWidget(target_label)


class InterleavedGridReadOnly(QWidget):
    """Word blocks in a flow layout; one block per alignment column, in source word order."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._layout = FlowLayout(self, spacing=Spacing.LG)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self._layout.setContentsMargins(0, Spacing.XS, 0, Spacing.XS)

    def build_grid(self, sentence: Sentence) -> None:
        self._clear()
        if not sentence.word_alignments:
            self._show_empty_message()
            return
        for alignment in sentence.sorted_alignments():
            self._layout.addWidget(self._block(sentence, alignment))

    def blocks(self) -> list[WordBlock]:
        return [w for w in self.findChildren(WordBlock) if w.parent() is self]

    def _block(self, sentence: Sentence, alignment: WordAlignment) -> WordBlock:
        targets = [sentence.target_tokens[index] for index in alignment.target_indices]
        return WordBlock(sentence.source_word(alignment), targets, alignment.status == "flagged")

    def _clear(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget() if item else None
            if widget:
                widget.setParent(None)  # hide now; deleteLater alone leaves it visible until the event loop runs
                widget.deleteLater()

    def _show_empty_message(self) -> None:
        label = QLabel("Noch keine Wort-für-Wort-Übersetzung")
        theme.set_role(label, "muted")
        label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._layout.addWidget(label)
