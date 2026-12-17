"""Reading view: sentence list on the left, the selected sentence as interlinear text on the right."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSplitter, QVBoxLayout, QWidget

from birkenbihl.gui.models.app_state import AppState
from birkenbihl.gui.widgets.sentence_list import SentenceList
from birkenbihl.gui.widgets.translation_display import TranslationDisplay
from birkenbihl.models.translation import Translation


class ViewModePanel(QWidget):
    """Master-detail: the list drives `AppState.select_sentence`, the display follows the state."""

    def __init__(self, state: AppState, parent: QWidget | None = None):
        super().__init__(parent)
        self._state = state
        self._sentence_list = SentenceList()
        self._translation_display = TranslationDisplay()
        self._init_ui()
        self._connect_signals()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._sentence_list)
        splitter.addWidget(self._translation_display)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([320, 800])
        layout.addWidget(splitter)

    def _connect_signals(self) -> None:
        self._state.translation_selected.connect(self._on_translation_selected)
        self._state.sentence_selected.connect(self._on_sentence_selected)
        self._sentence_list.sentence_selected.connect(self._state.select_sentence)

    def mark_playing(self, sentence_index: int | None) -> None:
        self._sentence_list.mark_playing(sentence_index)

    def _on_translation_selected(self, translation: Translation | None) -> None:
        if translation and translation.sentences:
            self._sentence_list.load_sentences(translation.sentences)
            self._translation_display.display_sentence(translation.sentences[0])
        else:
            self._sentence_list.clear()

    def _on_sentence_selected(self, index: int) -> None:
        translation = self._state.selected_translation
        if translation and 0 <= index < len(translation.sentences):
            self._translation_display.display_sentence(translation.sentences[index])
