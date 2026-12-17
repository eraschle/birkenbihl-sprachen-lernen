"""Inline progress: a message, a thin bar and a cancel button; hidden when idle."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QPushButton, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing


class ProgressWidget(QWidget):
    cancel_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._message_label = QLabel()
        self._progress_bar = QProgressBar()
        self._cancel_button = QPushButton("Abbrechen")
        self._is_indeterminate = False
        self._setup_ui()
        self.hide()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Spacing.MD)
        theme.set_role(self._message_label, "muted")
        layout.addWidget(self._message_label)
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setTextVisible(False)
        layout.addWidget(self._progress_bar, stretch=1)
        theme.set_role(self._cancel_button, "quiet")
        self._cancel_button.clicked.connect(self.cancel_requested.emit)
        layout.addWidget(self._cancel_button)

    def set_progress(self, value: float) -> None:
        self._progress_bar.setValue(int(value * 100))

    def set_message(self, message: str) -> None:
        self._message_label.setText(message)

    def start(self, message: str = "Übersetzen …", indeterminate: bool = False) -> None:
        self.set_message(message)
        self._is_indeterminate = indeterminate
        self._progress_bar.setRange(0, 0 if indeterminate else 100)
        if not indeterminate:
            self._progress_bar.setValue(0)
        self.show()

    def finish(self) -> None:
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(100)
        self._is_indeterminate = False
        self.hide()

    def set_cancel_enabled(self, enabled: bool) -> None:
        self._cancel_button.setEnabled(enabled)
