"""Toast: a short message at the bottom of a window instead of a modal dialog.

A toast without an action disappears on its own. A toast with an action ("Rückgängig") stays until the user
closes it or acts, because a timer would race the user.
"""

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing

AUTO_HIDE_MS = 4000


class Toast(QFrame):
    """Floats over its parent's bottom edge; call `show_message()`."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName(theme.TOAST_OBJECT_NAME)
        self._label = QLabel()
        self._action_button = QPushButton()
        self._close_button = QPushButton("✕")
        self._close_button.setToolTip("Schliessen")
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self._action: Callable[[], None] | None = None
        self._init_ui()
        parent.installEventFilter(self)
        self.hide()

    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(Spacing.LG, Spacing.SM, Spacing.SM, Spacing.SM)
        layout.setSpacing(Spacing.MD)
        layout.addWidget(self._label)
        self._action_button.clicked.connect(self._run_action)
        layout.addWidget(self._action_button)
        self._close_button.clicked.connect(self.hide)
        layout.addWidget(self._close_button)

    def show_message(self, text: str, action: str | None = None, on_action: Callable[[], None] | None = None) -> None:
        """Show the toast; with `action`, a button runs `on_action` and the toast waits for the user."""
        self._label.setText(text)
        self._action = on_action
        self._action_button.setText(action or "")
        self._action_button.setVisible(action is not None)
        self._timer.stop()
        if action is None:
            self._timer.start(AUTO_HIDE_MS)
        self.adjustSize()
        self._place()
        self.show()
        self.raise_()

    def _run_action(self) -> None:
        self.hide()
        if self._action:
            self._action()

    def _place(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self.adjustSize()
        x = (parent.width() - self.width()) // 2
        y = parent.height() - self.height() - Spacing.XL
        self.move(max(x, 0), max(y, 0))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt API)
        if event.type() == QEvent.Type.Resize and self.isVisible():
            self._place()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
