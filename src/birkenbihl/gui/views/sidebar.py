"""Sidebar: the list of saved translations, "Neue Übersetzung" and, at the bottom, the settings."""

from uuid import UUID

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.models.translation import Translation

SIDEBAR_WIDTH = 240


class Sidebar(QWidget):
    """Navigation column; emits what the user wants to see."""

    translation_selected = Signal(object)  # Translation
    translation_activated = Signal()  # the current translation was clicked again, e.g. to leave the settings page
    new_requested = Signal()
    settings_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._list = QListWidget()
        self._new_button = QPushButton("＋  Neue Übersetzung")
        self._settings_button = QPushButton("⚙  Einstellungen")
        self._init_ui()

    def _init_ui(self) -> None:
        self.setObjectName(theme.SIDEBAR_OBJECT_NAME)
        self.setFixedWidth(SIDEBAR_WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Spacing.MD, Spacing.LG, Spacing.MD, Spacing.MD)
        layout.setSpacing(Spacing.SM)

        title = QLabel("Birkenbihl")
        theme.set_role(title, "title")
        subtitle = QLabel("Sprachtrainer")
        theme.set_role(subtitle, "small")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(Spacing.MD)

        theme.set_role(self._new_button, "primary")
        self._new_button.clicked.connect(self.new_requested.emit)
        layout.addWidget(self._new_button)
        layout.addSpacing(Spacing.MD)

        section = QLabel("ÜBERSETZUNGEN")
        theme.set_role(section, "small")
        layout.addWidget(section)
        self._list.setObjectName(theme.DOCUMENT_LIST_OBJECT_NAME)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setWordWrap(True)
        self._list.currentItemChanged.connect(self._on_current_changed)
        self._list.itemClicked.connect(lambda _item: self.translation_activated.emit())
        layout.addWidget(self._list, stretch=1)

        theme.set_role(self._settings_button, "quiet")
        self._settings_button.clicked.connect(self.settings_requested.emit)
        layout.addWidget(self._settings_button)

    def set_translations(self, translations: list[Translation], selected: UUID | None) -> None:
        """Show all translations and highlight the selected one without emitting a selection."""
        self._list.blockSignals(True)
        self._list.clear()
        for translation in translations:
            item = QListWidgetItem(translation.title)
            item.setData(Qt.ItemDataRole.UserRole, translation)
            item.setToolTip(self._tooltip(translation))
            self._list.addItem(item)
            if translation.uuid == selected:
                self._list.setCurrentItem(item)
        if selected is None:
            self._list.setCurrentRow(-1)
        self._list.blockSignals(False)

    def titles(self) -> list[str]:
        return [self._list.item(i).text() for i in range(self._list.count())]

    def select_title(self, title: str) -> None:
        """Select the translation with this title as if the user clicked it."""
        for i in range(self._list.count()):
            if self._list.item(i).text() == title:
                self._list.setCurrentRow(i)
                self.translation_activated.emit()
                return

    def set_navigation_enabled(self, enabled: bool) -> None:
        """While editing, leaving the translation would lose changes, so the list and buttons are locked."""
        self._list.setEnabled(enabled)
        self._new_button.setEnabled(enabled)
        self._settings_button.setEnabled(enabled)

    def _tooltip(self, translation: Translation) -> str:
        review = sum(1 for sentence in translation.sentences if sentence.needs_review())
        parts = [
            f"{translation.source_language.name_de} → {translation.target_language.name_de}",
            f"{len(translation.sentences)} Sätze",
            f"Geändert {translation.updated_str()}",
        ]
        if review:
            parts.append(f"{review} zu prüfen")
        return "\n".join(parts)

    def _on_current_changed(self, current: QListWidgetItem | None, _previous: QListWidgetItem | None) -> None:
        if current is not None:
            self.translation_selected.emit(current.data(Qt.ItemDataRole.UserRole))
