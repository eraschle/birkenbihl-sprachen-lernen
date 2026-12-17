"""Draggable word tag for the alignment editor, movable by mouse or keyboard."""

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QCursor, QDrag, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QLabel, QWidget

from birkenbihl.gui.styles import theme


class WordTag(QLabel):
    """One target word; identified by its token position, so repeated words stay distinct.

    Mouse: drag the tag onto a column or the pool. Keyboard (tag focused): Left/Right move it to the
    neighbouring column, Delete/Backspace put it back into the pool.
    """

    drag_started = Signal()
    drag_ended = Signal()
    move_requested = Signal(int)  # -1: column to the left, +1: column to the right
    unassign_requested = Signal()

    def __init__(self, word: str, target_index: int, parent: QWidget | None = None):
        super().__init__(word, parent)
        self._word = word
        self._target_index = target_index
        theme.set_role(self, "wordTag")
        self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip("Ziehen oder mit Pfeiltasten verschieben, Entf legt das Wort zurück")

    def get_word(self) -> str:
        return self._word

    def get_target_index(self) -> int:
        return self._target_index

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))
            self.drag_started.emit()
            self._start_drag()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        if key == Qt.Key.Key_Left:
            self.move_requested.emit(-1)
        elif key == Qt.Key.Key_Right:
            self.move_requested.emit(+1)
        elif key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.unassign_requested.emit()
        else:
            super().keyPressEvent(event)

    def _start_drag(self) -> None:
        drag = QDrag(self)
        mime_data = QMimeData()
        mime_data.setText(str(self._target_index))
        drag.setMimeData(mime_data)
        drag.exec(Qt.DropAction.MoveAction)
        self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        self.drag_ended.emit()
