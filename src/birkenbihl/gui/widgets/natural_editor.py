"""Editor for the natural translation with a button that lets the AI align the words again."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing

GENERATE_LABEL = "✦ Wörter neu zuordnen (KI)"


class NaturalEditor(QWidget):
    text_changed = Signal(str)
    generate_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._text_edit = QTextEdit()
        self._generate_button = QPushButton(GENERATE_LABEL)
        self._hint = QLabel("Nach einer Änderung hier die Wort-für-Wort-Zuordnung von der KI neu erstellen lassen")
        self._init_ui()
        self._connect_signals()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Spacing.SM)
        self._text_edit.setPlaceholderText("Natürliche, flüssige Übersetzung des Satzes …")
        self._text_edit.setMaximumHeight(96)
        layout.addWidget(self._text_edit)
        row = QHBoxLayout()
        row.setSpacing(Spacing.MD)
        self._generate_button.setToolTip("Die KI ordnet die Wörter der natürlichen Übersetzung dem Original neu zu")
        row.addWidget(self._generate_button)
        theme.set_role(self._hint, "small")
        self._hint.setWordWrap(True)
        row.addWidget(self._hint, stretch=1)
        layout.addLayout(row)

    def _connect_signals(self) -> None:
        self._text_edit.textChanged.connect(lambda: self.text_changed.emit(self.get_text()))
        self._generate_button.clicked.connect(self.generate_requested.emit)

    def set_text(self, text: str) -> None:
        self._text_edit.blockSignals(True)
        self._text_edit.setPlainText(text)
        self._text_edit.blockSignals(False)

    def get_text(self) -> str:
        return self._text_edit.toPlainText()

    def set_edit_enabled(self, enabled: bool) -> None:
        self._text_edit.setEnabled(enabled)
        self._generate_button.setEnabled(enabled)

    def set_loading(self, loading: bool) -> None:
        self._generate_button.setText("Wird zugeordnet …" if loading else GENERATE_LABEL)
        self._generate_button.setEnabled(not loading)
