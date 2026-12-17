"""Main window: sidebar, one page at a time (translation, new translation, settings), player at the bottom."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QMessageBox, QStackedWidget, QVBoxLayout, QWidget

from birkenbihl.gui.models.app_services import AppServices
from birkenbihl.gui.models.app_state import AppMode, AppState
from birkenbihl.gui.models.notice import Notice
from birkenbihl.gui.styles.theme import ThemeManager
from birkenbihl.gui.viewmodels.settings_vm import SettingsViewModel
from birkenbihl.gui.views.create_mode_panel import CreateModePanel
from birkenbihl.gui.views.settings_view import SettingsView
from birkenbihl.gui.views.sidebar import Sidebar
from birkenbihl.gui.views.translation_view import TranslationView
from birkenbihl.gui.widgets.audio_bar import AudioBar
from birkenbihl.gui.widgets.toast import Toast
from birkenbihl.models.translation import Translation


class MainWindow(QMainWindow):
    """Composes the views; every notification ends up in one toast at the bottom."""

    PAGE_TRANSLATION = 0
    PAGE_CREATE = 1
    PAGE_SETTINGS = 2

    def __init__(self, services: AppServices, parent: QWidget | None = None):
        super().__init__(parent)
        self._services = services
        self._state = AppState(parent=self)
        self._theme = self._create_theme_manager()
        self._settings_viewmodel = SettingsViewModel(services.settings, parent=self)
        self._sidebar = Sidebar()
        self._pages = QStackedWidget()
        self._translation_view = TranslationView(services, self._state)
        self._create_panel = CreateModePanel(services.translation, services.settings, self._state)
        self._settings_view = SettingsView(self._settings_viewmodel)
        self._audio_bar = AudioBar(services.audio, self._state)
        self._central = QWidget()
        self._toast = Toast(self._pages)
        self._init_ui()
        self._create_menu_bar()
        self._connect_signals()
        self._theme.apply(self._settings_viewmodel.appearance)
        self._refresh_documents()
        self.resize(1280, 820)
        self.setMinimumSize(900, 600)

    @property
    def app_state(self) -> AppState:
        return self._state

    def _create_theme_manager(self) -> ThemeManager:
        app = QApplication.instance()
        assert isinstance(app, QApplication)
        return ThemeManager(app)

    def _init_ui(self) -> None:
        self.setWindowTitle("Birkenbihl Sprachtrainer")
        layout = QVBoxLayout(self._central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._sidebar)
        self._pages.addWidget(self._translation_view)
        self._pages.addWidget(self._create_panel)
        self._pages.addWidget(self._settings_view)
        body.addWidget(self._pages, stretch=1)
        layout.addLayout(body, stretch=1)
        self._audio_bar.hide()
        layout.addWidget(self._audio_bar)
        self.setCentralWidget(self._central)
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, self._audio_bar.toggle_playback)

    def _create_menu_bar(self) -> None:
        file_menu = self.menuBar().addMenu("&Datei")
        file_menu.addAction("&Neue Übersetzung", self._show_create_page)
        file_menu.addAction("&Einstellungen", self._show_settings_page)
        file_menu.addSeparator()
        file_menu.addAction("&Beenden", self.close)
        help_menu = self.menuBar().addMenu("&Hilfe")
        help_menu.addAction("Über &Birkenbihl", self._show_about)

    def _connect_signals(self) -> None:
        self._sidebar.translation_selected.connect(self._on_sidebar_selection)
        self._sidebar.translation_activated.connect(self._show_translation_page)
        self._sidebar.new_requested.connect(self._show_create_page)
        self._sidebar.settings_requested.connect(self._show_settings_page)
        self._state.mode_changed.connect(self._on_mode_changed)
        self._state.translation_selected.connect(self._on_translation_selected)
        self._state.translations_changed.connect(self._refresh_documents)
        self._settings_viewmodel.appearance_changed.connect(self._theme.apply)
        self._settings_viewmodel.error_occurred.connect(lambda text: self.notify(Notice(text)))
        for source in (self._translation_view, self._create_panel, self._settings_view, self._audio_bar):
            source.notification.connect(self.notify)
        self._audio_bar.playing_changed.connect(self._translation_view.mark_playing)

    def notify(self, notice: Notice) -> None:
        self._toast.show_message(notice.text, notice.action, notice.on_action)

    def _refresh_documents(self) -> None:
        selected = self._state.selected_translation
        translations = self._services.translation.list_all_translations()
        self._sidebar.set_translations(translations, selected.uuid if selected else None)
        if selected is None and translations and self._state.mode == AppMode.VIEW:
            self._sidebar.select_title(translations[0].title)

    def _on_sidebar_selection(self, translation: Translation) -> None:
        self._state.select_translation(translation)
        self._state.set_mode(AppMode.VIEW)
        self._pages.setCurrentIndex(self.PAGE_TRANSLATION)
        self._update_audio_bar()

    def _show_translation_page(self) -> None:
        if self._state.selected_translation is None:
            return
        self._state.set_mode(AppMode.VIEW)
        self._pages.setCurrentIndex(self.PAGE_TRANSLATION)
        self._update_audio_bar()

    def _on_translation_selected(self, translation: Translation | None) -> None:
        self._update_audio_bar()
        if translation is not None and self._pages.currentIndex() == self.PAGE_CREATE:
            self._pages.setCurrentIndex(self.PAGE_TRANSLATION)

    def _on_mode_changed(self, mode: AppMode) -> None:
        self._sidebar.set_navigation_enabled(mode != AppMode.EDIT)
        if mode == AppMode.CREATE:
            self._pages.setCurrentIndex(self.PAGE_CREATE)
        else:
            self._pages.setCurrentIndex(self.PAGE_TRANSLATION)
        self._update_audio_bar()

    def _show_create_page(self) -> None:
        self._state.set_mode(AppMode.CREATE)
        self._pages.setCurrentIndex(self.PAGE_CREATE)
        self._update_audio_bar()

    def _show_settings_page(self) -> None:
        self._pages.setCurrentIndex(self.PAGE_SETTINGS)
        self._update_audio_bar()

    def _update_audio_bar(self) -> None:
        on_translation_page = self._pages.currentIndex() == self.PAGE_TRANSLATION
        self._audio_bar.setVisible(on_translation_page and self._state.selected_translation is not None)

    def _show_about(self) -> None:
        text = "Birkenbihl Sprachtrainer\n\nDigitale Umsetzung der Vera F. Birkenbihl Sprachlernmethode.\n\nVersion 1.0"
        QMessageBox.about(self, "Über Birkenbihl", text)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self._settings_viewmodel.save_settings()
        event.accept()
