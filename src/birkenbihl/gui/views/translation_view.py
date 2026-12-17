"""Translation page: header with title, review badge and the one primary action; below it reading or editing."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from birkenbihl.gui.models.app_services import AppServices
from birkenbihl.gui.models.app_state import AppMode, AppState
from birkenbihl.gui.models.notice import Notice
from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.views.edit_mode_panel import EditModePanel
from birkenbihl.gui.views.view_mode_panel import ViewModePanel
from birkenbihl.models.translation import Translation


class TranslationView(QWidget):
    """Two states: VIEW (read and listen) and EDIT (correct the alignment).

    "Bearbeiten" switches to EDIT; there "Fertig" saves and "Abbrechen" restores. Without a translation the
    page shows an empty state.
    """

    notification = Signal(object)  # Notice

    def __init__(self, services: AppServices, app_state: AppState, parent: QWidget | None = None):
        super().__init__(parent)
        self._service = services.translation
        self._state = app_state
        self._title = QLabel()
        self._subtitle = QLabel()
        self._badge = QLabel()
        self._cancel_button = QPushButton("Abbrechen")
        self._edit_button = QPushButton("Bearbeiten")
        self._stack = QStackedWidget()
        self._empty_state = self._create_empty_state()
        self._view_panel = ViewModePanel(self._state)
        self._edit_panel = EditModePanel(self._service, services.settings, self._state)
        self._init_ui()
        self._connect_signals()
        self._show_translation(None)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Spacing.XL, Spacing.LG, Spacing.XL, Spacing.LG)
        layout.setSpacing(Spacing.LG)
        layout.addLayout(self._create_header())
        self._stack.addWidget(self._empty_state)
        self._stack.addWidget(self._view_panel)
        self._stack.addWidget(self._edit_panel)
        layout.addWidget(self._stack, stretch=1)

    def _create_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(Spacing.MD)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        theme.set_role(self._title, "title")
        theme.set_role(self._subtitle, "small")
        titles.addWidget(self._title)
        titles.addWidget(self._subtitle)
        header.addLayout(titles)
        theme.set_role(self._badge, "badge")
        self._badge.setProperty("tone", "warning")
        self._badge.setToolTip("Sätze mit unsicheren KI-Zuordnungen, im Bearbeiten-Modus prüfen")
        header.addWidget(self._badge, alignment=Qt.AlignmentFlag.AlignVCenter)
        header.addStretch()
        self._cancel_button.setToolTip("Änderungen verwerfen")
        header.addWidget(self._cancel_button)
        theme.set_role(self._edit_button, "primary")
        header.addWidget(self._edit_button)
        return header

    def _create_empty_state(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addStretch()
        title = QLabel("Keine Übersetzung ausgewählt")
        theme.set_role(title, "heading")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("Wähle links eine Übersetzung oder lege mit «Neue Übersetzung» eine an.")
        theme.set_role(hint, "muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addStretch()
        return widget

    def _connect_signals(self) -> None:
        self._state.mode_changed.connect(self._on_mode_changed)
        self._state.translation_selected.connect(self._show_translation)
        self._edit_button.clicked.connect(self._on_primary_clicked)
        self._cancel_button.clicked.connect(self._on_cancel_clicked)
        self._edit_panel.can_save_changed.connect(self._update_actions)
        self._edit_panel.notification.connect(self.notification.emit)

    def mark_playing(self, sentence_index: object) -> None:
        """Highlight the sentence the player is speaking (None: nothing plays)."""
        self._view_panel.mark_playing(sentence_index if isinstance(sentence_index, int) else None)

    def _show_translation(self, translation: Translation | None) -> None:
        if translation is None:
            self._title.setText("")
            self._subtitle.setText("")
        else:
            self._title.setText(translation.title)
            languages = f"{translation.source_language.name_de} → {translation.target_language.name_de}"
            self._subtitle.setText(f"{languages} · {len(translation.sentences)} Sätze")
        self._update_badge(translation)
        self._update_stack()
        self._update_actions()

    def _update_badge(self, translation: Translation | None) -> None:
        count = sum(1 for s in translation.sentences if s.needs_review()) if translation else 0
        self._badge.setText(f"{count} zu prüfen")
        self._badge.setVisible(count > 0)

    def _on_mode_changed(self, _mode: AppMode) -> None:
        self._update_stack()
        self._update_actions()

    def _update_stack(self) -> None:
        if self._state.selected_translation is None:
            self._stack.setCurrentWidget(self._empty_state)
        elif self._state.mode == AppMode.EDIT:
            self._stack.setCurrentWidget(self._edit_panel)
        else:
            self._stack.setCurrentWidget(self._view_panel)

    def _update_actions(self) -> None:
        editing = self._state.mode == AppMode.EDIT
        has_translation = self._state.selected_translation is not None
        self._cancel_button.setVisible(editing)
        self._edit_button.setVisible(has_translation)
        if editing:
            self._edit_button.setText("Fertig")
            self._edit_button.setToolTip("Änderungen speichern und zurück zum Lesen")
            self._edit_button.setEnabled(self._edit_panel.can_save() or not self._edit_panel.has_changes())
        else:
            self._edit_button.setText("Bearbeiten")
            self._edit_button.setToolTip("Natürliche Übersetzung und Wort-für-Wort-Zuordnung bearbeiten")
            self._edit_button.setEnabled(True)

    def _on_primary_clicked(self) -> None:
        if self._state.mode != AppMode.EDIT:
            self._state.set_mode(AppMode.EDIT)
            return
        if self._edit_panel.has_changes() and not self._edit_panel.save_changes():
            return
        self._state.set_mode(AppMode.VIEW)
        self._refresh_selected()

    def _on_cancel_clicked(self) -> None:
        self._edit_panel.cancel_changes()
        self._state.set_mode(AppMode.VIEW)

    def _refresh_selected(self) -> None:
        """Re-select the stored version so badge, list and reading view show what was saved."""
        selected = self._state.selected_translation
        if selected is not None:
            stored = self._service.get_translation(selected.uuid)
            self._state.select_translation(stored or selected)
            self._state.translations_changed.emit()
        if selected is not None and self._edit_panel.last_saved_from is not None:
            self.notification.emit(Notice("Gespeichert", "Rückgängig", self._edit_panel.undo_last_save))
