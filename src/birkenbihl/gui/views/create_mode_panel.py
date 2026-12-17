"""New translation: a form; the AI call runs in the background while the form shows its progress."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget

from birkenbihl.gui.models.app_state import AppMode, AppState
from birkenbihl.gui.models.notice import Notice
from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.utils.async_helper import AsyncWorker
from birkenbihl.gui.widgets.card import Card
from birkenbihl.gui.widgets.language_selector import LanguageSelector
from birkenbihl.gui.widgets.progress_widget import ProgressWidget
from birkenbihl.gui.widgets.provider_selector import ProviderSelector
from birkenbihl.models.languages import Language
from birkenbihl.models.requests import TranslationRequest
from birkenbihl.models.settings import ProviderConfig
from birkenbihl.models.translation import Sentence, Translation
from birkenbihl.services import language_service
from birkenbihl.services.settings_service import SettingsService
from birkenbihl.services.translation_service import TranslationService

MANUAL_PROVIDER = ProviderConfig(name="Manuell (ohne KI)", provider_type="manual", model="", api_key="")
FORM_WIDTH = 760


class CreateModePanel(QWidget):
    """Title, original text, languages and translator; "Übersetzen" saves and opens the editor."""

    notification = Signal(object)  # Notice

    def __init__(
        self,
        translation_service: TranslationService,
        settings_service: SettingsService,
        app_state: AppState,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._service = translation_service
        self._settings_service = settings_service
        self._state = app_state
        self._worker: AsyncWorker | None = None
        self._title_input = QLineEdit()
        self._text_input = QTextEdit()
        self._source_selector = LanguageSelector("Ausgangssprache", show_auto_detect=True, default_language="auto")
        self._target_selector = LanguageSelector("Zielsprache", show_auto_detect=False, default_language="de")
        self._provider_selector = ProviderSelector(self._providers_with_manual())
        self._progress = ProgressWidget()
        self._cancel_button = QPushButton("Abbrechen")
        self._create_button = QPushButton("Übersetzen")
        self._init_ui()
        self._connect_signals()
        self._validate_form()

    def _init_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(Spacing.XL, Spacing.LG, Spacing.XL, Spacing.LG)
        outer.setSpacing(Spacing.LG)
        title = QLabel("Neue Übersetzung")
        theme.set_role(title, "title")
        outer.addWidget(title)
        card = Card()
        card.setMaximumWidth(FORM_WIDTH)
        card.add_widget(self._field("Titel", self._title_input))
        self._title_input.setPlaceholderText("z. B. Lektion 3: Am Bahnhof")
        self._text_input.setPlaceholderText("Originaltext in der Fremdsprache, ein Satz oder ein ganzer Text …")
        self._text_input.setMinimumHeight(180)
        card.add_widget(self._field("Originaltext", self._text_input))
        selectors = QHBoxLayout()
        selectors.setSpacing(Spacing.MD)
        selectors.addWidget(self._source_selector)
        selectors.addWidget(self._target_selector)
        selectors.addWidget(self._provider_selector)
        card.add_layout(selectors)
        card.add_widget(self._progress)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self._cancel_button)
        theme.set_role(self._create_button, "primary")
        buttons.addWidget(self._create_button)
        card.add_layout(buttons)
        outer.addWidget(card)
        outer.addStretch()

    def _field(self, label_text: str, widget: QWidget) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Spacing.XS)
        label = QLabel(label_text)
        theme.set_role(label, "muted")
        layout.addWidget(label)
        layout.addWidget(widget)
        return container

    def _connect_signals(self) -> None:
        self._title_input.textChanged.connect(self._validate_form)
        self._text_input.textChanged.connect(self._validate_form)
        self._provider_selector.provider_selected.connect(self._validate_form)
        self._cancel_button.clicked.connect(self._on_cancel_clicked)
        self._create_button.clicked.connect(self._on_create_clicked)
        self._progress.cancel_requested.connect(self._on_progress_cancel)
        self._state.mode_changed.connect(self._on_mode_changed)

    def _on_mode_changed(self, mode: AppMode) -> None:
        if mode == AppMode.CREATE:
            self._provider_selector.update_data(self._providers_with_manual())
            self._title_input.setFocus()

    def _validate_form(self) -> None:
        is_valid = bool(self._title_input.text().strip() and self._text_input.toPlainText().strip())
        self._create_button.setEnabled(is_valid and self._worker is None)
        provider = self._provider_selector.get_selected_provider()
        self._create_button.setText("Anlegen" if self._is_manual(provider) else "Übersetzen")

    def _on_cancel_clicked(self) -> None:
        self._clear_form()
        self._state.set_mode(AppMode.VIEW)

    def _on_create_clicked(self) -> None:
        provider = self._provider_selector.get_selected_provider()
        if self._is_manual(provider):
            self._finish(self._create_manual_translation(*self._form_values()))
            return
        if provider is None:
            self.notification.emit(Notice("Kein Übersetzer gewählt"))
            return
        self._start_ai_translation(provider)

    def _start_ai_translation(self, provider: ProviderConfig) -> None:
        try:
            title, text, source, target = self._form_values()
        except Exception as error:
            self.notification.emit(Notice(str(error)))
            return
        self._set_busy(True, f"Übersetze mit {provider.name} … das dauert je nach Länge einige Sekunden")
        self._worker = AsyncWorker(self._create_ai_translation, title, text, source, target, provider)
        self._worker.task_completed.connect(self._on_ai_success)
        self._worker.task_failed.connect(self._on_ai_error)
        self._worker.start()

    def _on_ai_success(self, translation: object) -> None:
        self._worker = None
        self._set_busy(False)
        if isinstance(translation, Translation):
            self._finish(translation)

    def _on_ai_error(self, message: str) -> None:
        self._worker = None
        self._set_busy(False)
        self.notification.emit(Notice(f"Übersetzung fehlgeschlagen: {message}"))

    def _on_progress_cancel(self) -> None:
        if self._worker is not None:
            self._worker.stop()
            self._worker = None
        self._set_busy(False)
        self.notification.emit(Notice("Übersetzung abgebrochen"))

    def _finish(self, translation: Translation) -> None:
        try:
            saved = self._service.save_translation(translation)
        except Exception as error:
            self.notification.emit(Notice(f"Speichern fehlgeschlagen: {error}"))
            return
        self._clear_form()
        self._state.select_translation(saved)
        self._state.translations_changed.emit()
        self._state.set_mode(AppMode.EDIT)

    def _set_busy(self, busy: bool, message: str = "") -> None:
        for widget in (self._title_input, self._text_input, self._source_selector, self._target_selector):
            widget.setEnabled(not busy)
        self._provider_selector.set_enabled(not busy)
        if busy:
            self._progress.start(message, indeterminate=True)
        else:
            self._progress.finish()
        self._validate_form()

    def _form_values(self) -> tuple[str, str, Language, Language]:
        title = self._title_input.text().strip()
        text = self._text_input.toPlainText().strip()
        return title, text, self._get_source_language(), self._get_target_language()

    def _create_ai_translation(
        self, title: str, text: str, source_lang: Language, target_lang: Language, provider: ProviderConfig
    ) -> Translation:
        request = TranslationRequest(
            text=text, source_lang=source_lang, target_lang=target_lang, title=title, provider=provider
        )
        return self._service.translate(request)

    def _create_manual_translation(
        self, title: str, text: str, source_lang: Language, target_lang: Language
    ) -> Translation:
        sentence = Sentence(source_text=text, natural_translation="", word_alignments=[])
        return Translation(title=title, source_language=source_lang, target_language=target_lang, sentences=[sentence])

    def _get_source_language(self) -> Language:
        code = self._source_selector.get_selected_language()
        if code == "auto":
            return language_service.detect_language(self._text_input.toPlainText().strip())
        return language_service.get_language_by(code)

    def _get_target_language(self) -> Language:
        return language_service.get_language_by(self._target_selector.get_selected_language())

    def _providers_with_manual(self) -> list[ProviderConfig]:
        return [*self._settings_service.get_settings().providers, MANUAL_PROVIDER]

    def _is_manual(self, provider: ProviderConfig | None) -> bool:
        return provider is not None and provider.provider_type == "manual"

    def _clear_form(self) -> None:
        self._title_input.clear()
        self._text_input.clear()
