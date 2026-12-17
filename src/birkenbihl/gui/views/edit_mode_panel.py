"""Edit view: sentence list, natural translation editor and the drag&drop alignment editor."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QScrollArea, QSplitter, QVBoxLayout, QWidget

from birkenbihl.gui.models.app_state import AppState
from birkenbihl.gui.models.notice import Notice
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.utils.async_helper import AsyncWorker
from birkenbihl.gui.widgets.card import Card
from birkenbihl.gui.widgets.interleaved_grid_editable import InterleavedGridEditable
from birkenbihl.gui.widgets.natural_editor import NaturalEditor
from birkenbihl.gui.widgets.sentence_list import SentenceList
from birkenbihl.models import dateutils
from birkenbihl.models.requests import AlignmentRequest
from birkenbihl.models.settings import ProviderConfig
from birkenbihl.models.translation import Translation, WordAlignment
from birkenbihl.services.settings_service import SettingsService
from birkenbihl.services.translation_service import TranslationService


class EditModePanel(QWidget):
    """Edits a copy of the selected translation; the page header saves ("Fertig") or discards ("Abbrechen").

    Saving keeps the previous stored version, so "Rückgängig" in the toast can restore it.
    """

    can_save_changed = Signal(bool)
    notification = Signal(object)  # Notice

    def __init__(
        self,
        service: TranslationService,
        settings_service: SettingsService,
        state: AppState,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._service = service
        self._settings_service = settings_service
        self._state = state
        self._current_translation: Translation | None = None
        self._original_translation: Translation | None = None  # backup for cancel
        self.last_saved_from: Translation | None = None  # stored version before the last save, for undo
        self._current_sentence_index = 0
        self._has_unsaved_changes = False
        self._is_valid = True
        self._worker: AsyncWorker | None = None
        self._sentence_list = SentenceList()
        self._natural_editor = NaturalEditor()
        self._interleaved_grid = InterleavedGridEditable()
        self._init_ui()
        self._connect_signals()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._sentence_list)
        splitter.addWidget(self._create_editor_column())
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([320, 800])
        layout.addWidget(splitter)

    def _create_editor_column(self) -> QWidget:
        """Both cards in a scroll area: a long sentence wraps into many rows of columns."""
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Spacing.MD)
        natural = Card("Natürliche Übersetzung")
        natural.add_widget(self._natural_editor)
        layout.addWidget(natural)
        grid = Card("Wort-für-Wort")
        grid.add_widget(self._interleaved_grid)
        layout.addWidget(grid, stretch=1)
        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        return scroll

    def _connect_signals(self) -> None:
        self._state.translation_selected.connect(self._on_translation_loaded)
        self._sentence_list.sentence_selected.connect(self._on_sentence_selected)
        self._natural_editor.text_changed.connect(self._on_text_changed)
        self._natural_editor.generate_requested.connect(self._on_generate_clicked)
        self._interleaved_grid.alignments_changed.connect(self._on_alignments_changed)
        self._interleaved_grid.validation_error.connect(self._on_validation_error)

    def has_changes(self) -> bool:
        return self._has_unsaved_changes

    def can_save(self) -> bool:
        return self._has_unsaved_changes and self._is_valid

    def save_changes(self) -> bool:
        """Persist the edited translation; returns False (with a notice) when it failed."""
        if not self.can_save() or not self._current_translation:
            return False
        try:
            self.last_saved_from = self._original_translation
            self._service.save_translation(self._current_translation)
        except Exception as error:
            self.last_saved_from = None
            self.notification.emit(Notice(f"Speichern fehlgeschlagen: {error}"))
            return False
        self._original_translation = self._current_translation.model_copy(deep=True)
        self._set_changed(False)
        return True

    def undo_last_save(self) -> None:
        """Restore the version that was stored before the last save."""
        if self.last_saved_from is None:
            return
        restored = self._service.save_translation(self.last_saved_from)
        self.last_saved_from = None
        self._state.select_translation(restored)
        self._state.translations_changed.emit()
        self.notification.emit(Notice("Vorherige Fassung wiederhergestellt"))

    def cancel_changes(self) -> None:
        """Drop the edits and show the translation as it was when editing started."""
        if self._original_translation is None:
            return
        self._state.select_translation(self._original_translation)

    def _on_translation_loaded(self, translation: Translation | None) -> None:
        self._original_translation = translation.model_copy(deep=True) if translation else None
        self._current_translation = translation
        self._current_sentence_index = 0
        self._set_changed(False)
        if translation and translation.sentences:
            self._natural_editor.set_edit_enabled(True)
            self._sentence_list.load_sentences(translation.sentences)
            self._load_sentence(0)
        else:
            self._natural_editor.set_text("")
            self._natural_editor.set_edit_enabled(False)

    def _on_sentence_selected(self, index: int) -> None:
        if self._current_translation:
            self._load_sentence(index)

    def _load_sentence(self, index: int) -> None:
        if not self._current_translation:
            return
        sentence = self._current_translation.sentences[index]
        self._natural_editor.set_text(sentence.natural_translation)
        self._interleaved_grid.build_grid(sentence)
        self._current_sentence_index = index

    def _on_text_changed(self, _new_text: str) -> None:
        self._set_changed(True)

    def _on_alignments_changed(self, alignments: list[WordAlignment]) -> None:
        if not self._current_translation:
            return
        sentence = self._current_translation.sentences[self._current_sentence_index]
        sentence.word_alignments = alignments
        self._current_translation.updated_at = dateutils.create_now()
        self._set_changed(True)

    def _on_validation_error(self, error_msg: str) -> None:
        self._is_valid = not error_msg
        self.can_save_changed.emit(self.can_save())

    def _set_changed(self, changed: bool) -> None:
        self._has_unsaved_changes = changed
        self.can_save_changed.emit(self.can_save())

    def _on_generate_clicked(self) -> None:
        if not self._current_translation:
            return
        provider_config = self._settings_service.get_default_provider()
        if not provider_config:
            self.notification.emit(Notice("Kein Standard-Provider konfiguriert (Einstellungen → KI-Provider)"))
            return
        self._start_ai_generation(provider_config)

    def _start_ai_generation(self, provider_config: ProviderConfig) -> None:
        if not self._current_translation:
            return
        self._natural_editor.set_loading(True)
        sentence = self._current_translation.sentences[self._current_sentence_index]
        request = AlignmentRequest(
            sentence.source_text,
            self._natural_editor.get_text(),
            self._current_translation.source_language,
            self._current_translation.target_language,
            provider_config,
        )
        self._worker = AsyncWorker(self._service.generate_alignment, request)
        self._worker.task_completed.connect(self._on_generation_success)
        self._worker.task_failed.connect(self._on_generation_error)
        self._worker.start()

    def _on_generation_success(self, new_alignments: object) -> None:
        self._natural_editor.set_loading(False)
        self._worker = None
        if not self._current_translation or not isinstance(new_alignments, list):
            return
        sentence = self._current_translation.sentences[self._current_sentence_index]
        sentence.natural_translation = self._natural_editor.get_text()
        sentence.word_alignments = new_alignments
        self._current_translation.updated_at = dateutils.create_now()
        self._interleaved_grid.build_grid(sentence)
        self._set_changed(True)

    def _on_generation_error(self, error_message: str) -> None:
        self._natural_editor.set_loading(False)
        self._worker = None
        self.notification.emit(Notice(f"KI-Zuordnung fehlgeschlagen: {error_message}"))
