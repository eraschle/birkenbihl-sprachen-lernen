"""Pool for the target words that belong to no column yet."""

from PySide6.QtCore import Signal
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.widgets.flow_layout import flow_container
from birkenbihl.gui.widgets.word_tag import WordTag


class UnassignedPool(QFrame):
    """Drop target shown below the columns: "Nicht zugeordnet: Tag Tag Tag"."""

    word_dropped = Signal(int)  # target index of the dropped word

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._tags: list[WordTag] = []
        self._tags_widget, self._tags_layout = flow_container(spacing=Spacing.SM)
        self._init_ui()

    def _init_ui(self) -> None:
        self.setObjectName(theme.UNASSIGNED_POOL_OBJECT_NAME)
        self.setAcceptDrops(True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(Spacing.MD, Spacing.SM, Spacing.MD, Spacing.SM)
        layout.setSpacing(Spacing.MD)
        label = QLabel("Nicht zugeordnet")
        theme.set_role(label, "muted")
        layout.addWidget(label)
        layout.addWidget(self._tags_widget, stretch=1)

    def add_tag(self, tag: WordTag) -> None:
        self._tags.append(tag)
        self._tags_layout.addWidget(tag)

    def remove_tag(self, tag: WordTag) -> None:
        if tag in self._tags:
            self._tags.remove(tag)
            self._tags_layout.removeWidget(tag)
            tag.setParent(None)
            tag.deleteLater()

    def get_tags(self) -> list[WordTag]:
        return self._tags.copy()

    def is_empty(self) -> bool:
        return not self._tags

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()
            theme.set_state(self, "highlighted", True)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        theme.set_state(self, "highlighted", False)

    def dropEvent(self, event: QDropEvent) -> None:
        self.word_dropped.emit(int(event.mimeData().text()))
        theme.set_state(self, "highlighted", False)
        event.acceptProposedAction()
