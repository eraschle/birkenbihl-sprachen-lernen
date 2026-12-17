"""Settings page: AI providers, appearance and target language, speech output."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from birkenbihl.gui.models.notice import Notice
from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.viewmodels.settings_vm import SettingsViewModel
from birkenbihl.gui.widgets.card import Card
from birkenbihl.gui.widgets.language_combo import LanguageCombo
from birkenbihl.models.settings import ProviderConfig
from birkenbihl.providers import catalog
from birkenbihl.services import language_service as ls

APPEARANCES = [("System folgen", "auto"), ("Hell", "light"), ("Dunkel", "dark")]
PAGE_WIDTH = 760


class ProviderDialog(QDialog):
    """Add or edit one AI provider; problems are shown inline, not as a dialog on the dialog."""

    def __init__(self, provider_config: ProviderConfig | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Provider hinzufügen" if provider_config is None else "Provider bearbeiten")
        self.setMinimumWidth(520)
        self._provider_config = provider_config
        self.name_edit = QLineEdit()
        self.type_combo = QComboBox()
        self.model_combo = QComboBox()
        self.api_key_edit = QLineEdit()
        self.base_url_edit = QLineEdit()
        self.base_url_label = QLabel("Basis-URL")
        self.is_default_check = QCheckBox("Als Standard verwenden")
        self._error_label = QLabel()
        self._init_ui()
        if provider_config:
            self._populate_fields()
        else:
            self._update_auto_name()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Spacing.XL, Spacing.XL, Spacing.XL, Spacing.XL)
        layout.setSpacing(Spacing.LG)
        form = QFormLayout()
        form.setSpacing(Spacing.MD)
        for provider in catalog.list_providers():
            self.type_combo.addItem(provider.display_name, userData=provider.provider_type.value)
        self.model_combo.setEditable(True)
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Name", self.name_edit)
        form.addRow("Anbieter", self.type_combo)
        form.addRow("Modell", self.model_combo)
        form.addRow("API-Key", self.api_key_edit)
        form.addRow(self.base_url_label, self.base_url_edit)
        form.addRow("", self.is_default_check)
        layout.addLayout(form)
        theme.set_role(self._error_label, "status")
        self._error_label.setProperty("tone", "error")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        layout.addWidget(self._error_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.type_combo.currentIndexChanged.connect(self._on_provider_type_changed)
        self.model_combo.currentTextChanged.connect(self._on_provider_or_model_changed)
        self._update_base_url_visibility()

    def _populate_fields(self) -> None:
        if not self._provider_config:
            return
        self._set_provider_type_by_code(self._provider_config.provider_type)
        self._populate_models_for_provider(self._provider_config.provider_type)
        self.model_combo.setCurrentText(self._provider_config.model)
        self.api_key_edit.setText(self._provider_config.api_key)
        self.base_url_edit.setText(self._provider_config.api_url or "")
        self.is_default_check.setChecked(self._provider_config.is_default)
        self._update_base_url_visibility()
        self.name_edit.setText(self._provider_config.name)  # last: the combos above regenerate the name

    def _set_provider_type_by_code(self, provider_type: str) -> None:
        index = self.type_combo.findData(provider_type)
        if index >= 0:
            self.type_combo.setCurrentIndex(index)

    def _populate_models_for_provider(self, provider_type: str) -> None:
        if not catalog.is_supported(provider_type):
            return
        self.model_combo.clear()
        for model_name in catalog.suggested_models(provider_type):
            self.model_combo.addItem(model_name)

    def _on_provider_type_changed(self) -> None:
        provider_type = self.type_combo.currentData()
        if provider_type:
            self._populate_models_for_provider(provider_type)
        self._on_provider_or_model_changed()

    def _on_provider_or_model_changed(self) -> None:
        self._update_auto_name()
        self._update_base_url_visibility()

    def _update_auto_name(self) -> None:
        model_name = self.model_combo.currentText().strip()
        display_name = self.type_combo.currentText()
        self.name_edit.setText(f"{display_name} - {model_name}" if model_name else display_name)

    def _update_base_url_visibility(self) -> None:
        provider_type = self.type_combo.currentData()
        if not provider_type or not catalog.is_supported(provider_type):
            return
        requires_api_url = catalog.get_provider_info(provider_type).requires_api_url
        self.base_url_label.setVisible(requires_api_url)
        self.base_url_edit.setVisible(requires_api_url)

    def _on_accept(self) -> None:
        problem = self._validation_problem()
        if problem:
            self._error_label.setText(problem)
            self._error_label.show()
            return
        self.accept()

    def _validation_problem(self) -> str | None:
        if not self.name_edit.text().strip():
            return "Bitte einen Namen eingeben."
        if not self.model_combo.currentText().strip():
            return "Bitte ein Modell wählen oder eingeben."
        if not self.api_key_edit.text().strip():
            return "Bitte den API-Key eingeben."
        return None

    def get_provider(self) -> ProviderConfig | None:
        if self._validation_problem():
            return None
        return ProviderConfig(
            name=self.name_edit.text().strip(),
            provider_type=self.type_combo.currentData(),
            model=self.model_combo.currentText().strip(),
            api_key=self.api_key_edit.text().strip(),
            api_url=self.base_url_edit.text().strip() or None,
            is_default=self.is_default_check.isChecked(),
        )


class SettingsView(QWidget):
    notification = Signal(object)  # Notice

    def __init__(self, viewmodel: SettingsViewModel, parent: QWidget | None = None):
        super().__init__(parent)
        self._view_model = viewmodel
        self.provider_list = QListWidget()
        self.add_btn = QPushButton("Hinzufügen")
        self.edit_btn = QPushButton("Bearbeiten")
        self.delete_btn = QPushButton("Entfernen")
        self.set_default_btn = QPushButton("Als Standard")
        self._appearance_combo = QComboBox()
        self._language_combo = LanguageCombo()
        self._audio_provider_combo = QComboBox()
        self._elevenlabs_key_edit = QLineEdit()
        self._elevenlabs_voice_edit = QLineEdit()
        self._init_ui()
        self._connect_signals()
        self._view_model.load_settings()

    def _init_ui(self) -> None:
        content = QWidget()
        content.setMaximumWidth(PAGE_WIDTH)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(Spacing.XL, Spacing.LG, Spacing.XL, Spacing.LG)
        layout.setSpacing(Spacing.LG)
        title = QLabel("Einstellungen")
        theme.set_role(title, "title")
        layout.addWidget(title)
        layout.addWidget(self._create_provider_card())
        layout.addWidget(self._create_general_card())
        layout.addWidget(self._create_audio_card())
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _create_provider_card(self) -> Card:
        card = Card("KI-Provider")
        hint = QLabel("Der Standard-Provider übersetzt und ordnet die Wörter zu; API-Keys bleiben lokal.")
        theme.set_role(hint, "small")
        hint.setWordWrap(True)
        card.add_widget(hint)
        self.provider_list.setMinimumHeight(120)
        card.add_widget(self.provider_list)
        buttons = QHBoxLayout()
        buttons.setSpacing(Spacing.SM)
        for button in (self.add_btn, self.edit_btn, self.delete_btn, self.set_default_btn):
            buttons.addWidget(button)
        buttons.addStretch()
        card.add_layout(buttons)
        return card

    def _create_general_card(self) -> Card:
        card = Card("Allgemein")
        form = QFormLayout()
        form.setSpacing(Spacing.MD)
        for label, value in APPEARANCES:
            self._appearance_combo.addItem(label, userData=value)
        form.addRow("Erscheinungsbild", self._appearance_combo)
        self._language_combo.add_languages(ls.get_languages(with_auto_detect=False))
        form.addRow("Zielsprache", self._language_combo)
        card.add_layout(form)
        return card

    def _create_audio_card(self) -> Card:
        card = Card("Aussprache")
        form = QFormLayout()
        form.setSpacing(Spacing.MD)
        self._audio_provider_combo.addItem("Piper (lokal, kostenlos)", userData="piper")
        self._audio_provider_combo.addItem("ElevenLabs bevorzugen (Cloud)", userData="elevenlabs")
        self._elevenlabs_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._elevenlabs_key_edit.setPlaceholderText("Nur nötig für ElevenLabs")
        self._elevenlabs_voice_edit.setPlaceholderText("Leer = Standardstimme")
        form.addRow("Sprachausgabe", self._audio_provider_combo)
        form.addRow("ElevenLabs API-Key", self._elevenlabs_key_edit)
        form.addRow("ElevenLabs Voice-ID", self._elevenlabs_voice_edit)
        card.add_layout(form)
        piper_hint = "Piper spricht lokal und lädt pro Sprache einmalig eine Stimme (~60 MB)."
        cloud_hint = "Sprachen ohne Piper-Stimme (z. B. Japanisch) brauchen einen ElevenLabs-API-Key."
        hint = QLabel(f"{piper_hint} {cloud_hint}")
        theme.set_role(hint, "small")
        hint.setWordWrap(True)
        card.add_widget(hint)
        return card

    def _connect_signals(self) -> None:
        self.add_btn.clicked.connect(self._on_add_provider)
        self.edit_btn.clicked.connect(self._on_edit_provider)
        self.delete_btn.clicked.connect(self._on_delete_provider)
        self.set_default_btn.clicked.connect(self._on_set_default)
        self.provider_list.currentRowChanged.connect(self._update_provider_buttons)
        self._appearance_combo.currentIndexChanged.connect(self._on_appearance_changed)
        self._language_combo.currentIndexChanged.connect(self._on_target_language_changed)
        self._audio_provider_combo.currentIndexChanged.connect(self._on_audio_changed)
        self._elevenlabs_key_edit.editingFinished.connect(self._on_audio_changed)
        self._elevenlabs_voice_edit.editingFinished.connect(self._on_audio_changed)
        self._view_model.settings_loaded.connect(self._on_settings_loaded)
        self._view_model.provider_added.connect(self._refresh_provider_list)
        self._view_model.provider_updated.connect(self._refresh_provider_list)
        self._view_model.provider_deleted.connect(self._refresh_provider_list)
        self._view_model.default_provider_changed.connect(self._refresh_provider_list)

    def _on_settings_loaded(self) -> None:
        self._refresh_provider_list()
        self._appearance_combo.setCurrentIndex(self._appearance_combo.findData(self._view_model.appearance))
        self._language_combo.set_language(self._view_model.target_language)
        audio = self._view_model.audio
        self._audio_provider_combo.setCurrentIndex(self._audio_provider_combo.findData(audio.provider))
        self._elevenlabs_key_edit.setText(audio.elevenlabs_api_key)
        self._elevenlabs_voice_edit.setText(audio.elevenlabs_voice_id)

    def _on_appearance_changed(self) -> None:
        self._view_model.update_appearance(self._appearance_combo.currentData())

    def _on_target_language_changed(self) -> None:
        language = self._language_combo.current_language()
        if language:
            self._view_model.update_target_language(language.code)

    def _on_audio_changed(self) -> None:
        changes = {
            "provider": self._audio_provider_combo.currentData(),
            "elevenlabs_api_key": self._elevenlabs_key_edit.text().strip(),
            "elevenlabs_voice_id": self._elevenlabs_voice_edit.text().strip(),
        }
        # update a copy so audio settings edited elsewhere (speech speed in the player) are kept
        self._view_model.update_audio(self._view_model.audio.model_copy(update=changes))

    def _refresh_provider_list(self) -> None:
        current = self.provider_list.currentRow()
        self.provider_list.clear()
        for provider in self._view_model.providers:
            marker = "  ·  Standard" if provider.is_default else ""
            item = QListWidgetItem(f"{provider.name}{marker}")
            item.setToolTip(f"{provider.provider_type} / {provider.model}")
            self.provider_list.addItem(item)
        if 0 <= current < self.provider_list.count():
            self.provider_list.setCurrentRow(current)
        self._update_provider_buttons()

    def _update_provider_buttons(self) -> None:
        has_selection = self.provider_list.currentRow() >= 0
        for button in (self.edit_btn, self.delete_btn, self.set_default_btn):
            button.setEnabled(has_selection)

    def _on_add_provider(self) -> None:
        dialog = ProviderDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted and (provider := dialog.get_provider()):
            self._view_model.add_provider(provider)

    def _on_edit_provider(self) -> None:
        index = self.provider_list.currentRow()
        if index < 0:
            return
        dialog = ProviderDialog(self._view_model.providers[index], parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted and (provider := dialog.get_provider()):
            self._view_model.update_provider(index, provider)

    def _on_delete_provider(self) -> None:
        index = self.provider_list.currentRow()
        if index < 0:
            return
        name = self._view_model.providers[index].name
        reply = QMessageBox.question(
            self,
            "Provider entfernen",
            f"«{name}» wirklich entfernen? Der API-Key geht damit verloren.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._view_model.delete_provider(index)
            self.notification.emit(Notice(f"Provider «{name}» entfernt"))

    def _on_set_default(self) -> None:
        index = self.provider_list.currentRow()
        if index >= 0:
            self._view_model.set_default_provider(index)
