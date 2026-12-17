"""Numbered list of the original sentences; marks sentences to review and the one being played."""

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, Qt, Signal
from PySide6.QtWidgets import QListWidget, QListWidgetItem

from birkenbihl.models.translation import Sentence

PREVIEW_LENGTH = 60


class SentenceList(QListWidget):
    sentence_selected = Signal(int)

    def __init__(self, parent=None) -> None:  # type: ignore[no-untyped-def]
        super().__init__(parent)
        self._playing: int | None = None
        self.setWordWrap(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def load_sentences(self, sentences: list[Sentence]) -> None:
        self.clear()
        self._playing = None
        for index, sentence in enumerate(sentences):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, index)
            item.setData(Qt.ItemDataRole.UserRole + 1, sentence.needs_review())
            item.setData(Qt.ItemDataRole.UserRole + 2, self._preview(sentence.source_text))
            self.addItem(item)
            self._render_item(item)
        if sentences:
            self.setCurrentRow(0)

    def select_sentence(self, index: int) -> None:
        if 0 <= index < self.count():
            self.setCurrentRow(index)

    def mark_playing(self, index: int | None) -> None:
        """Prefix the sentence being spoken with a play marker and scroll to it."""
        self._playing = index
        for row in range(self.count()):
            self._render_item(self.item(row))
        if index is not None and 0 <= index < self.count():
            self.scrollToItem(self.item(index))

    def currentChanged(  # noqa: N802 (Qt API)
        self, current: QModelIndex | QPersistentModelIndex, previous: QModelIndex | QPersistentModelIndex
    ) -> None:
        super().currentChanged(current, previous)
        if current.isValid():
            self.sentence_selected.emit(self.item(current.row()).data(Qt.ItemDataRole.UserRole))

    def _render_item(self, item: QListWidgetItem) -> None:
        index = item.data(Qt.ItemDataRole.UserRole)
        marker = "▶ " if index == self._playing else ""
        review = "  ⚠" if item.data(Qt.ItemDataRole.UserRole + 1) else ""
        item.setText(f"{marker}{index + 1}. {item.data(Qt.ItemDataRole.UserRole + 2)}{review}")
        item.setToolTip("Unsichere Zuordnung, bitte prüfen" if review else "")

    def _preview(self, text: str) -> str:
        if len(text) <= PREVIEW_LENGTH:
            return text
        return text[: PREVIEW_LENGTH - 1] + "…"
