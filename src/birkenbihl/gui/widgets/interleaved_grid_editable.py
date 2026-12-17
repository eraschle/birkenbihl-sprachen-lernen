"""Editable interlinear grid: drag (or move by keyboard) target words between source-word columns."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from birkenbihl.gui.models.grid_state import GridState, build_grid_state
from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.widgets.flow_layout import flow_container
from birkenbihl.gui.widgets.grid_column import GridColumn
from birkenbihl.gui.widgets.unassigned_pool import UnassignedPool
from birkenbihl.gui.widgets.word_tag import WordTag
from birkenbihl.models.translation import Sentence


class InterleavedGridEditable(QWidget):
    """Renders a GridState and forwards every edit to it; the state holds all editing rules.

    Layout:
        [Column] [Column] [Column] ...   wrapping like text
        [Unassigned pool]
        validation message
    """

    alignments_changed = Signal(list)
    validation_error = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._columns: list[GridColumn] = []
        self._grid_state: GridState | None = None
        self._focus_target: int | None = None  # tag to focus after a keyboard move re-renders the grid
        self._columns_widget, self._columns_layout = flow_container(spacing=Spacing.SM)
        self._pool = UnassignedPool()
        self._error_label = QLabel()
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(Spacing.MD)
        layout.addWidget(self._columns_widget)
        self._pool.word_dropped.connect(lambda target_index: self._on_drop(target_index, None))
        layout.addWidget(self._pool)
        theme.set_role(self._error_label, "status")
        self._error_label.setProperty("tone", "error")
        self._error_label.setWordWrap(True)
        layout.addWidget(self._error_label)
        layout.addStretch()

    def build_grid(self, sentence: Sentence) -> None:
        self._grid_state = build_grid_state(sentence)
        self._render()
        self._validate()

    def grid_state(self) -> GridState | None:
        """Current editing state (None before a sentence is loaded)."""
        return self._grid_state

    def _on_drop(self, target_index: int, column_index: int | None) -> None:
        """Move a dropped word; column_index None means the unassigned pool."""
        if not self._grid_state:
            return
        self._grid_state.move(target_index, column_index)
        self._apply_change()

    def _on_keyboard_move(self, target_index: int, direction: int) -> None:
        """Move a focused tag to the neighbouring column (from the pool: to the first or last column)."""
        if not self._grid_state:
            return
        current = self._column_of(target_index)
        last = len(self._grid_state.columns) - 1
        if current is None:
            destination = 0 if direction > 0 else last
        else:
            destination = min(max(current + direction, 0), last)
            if destination == current:
                return
        self._focus_target = target_index
        self._on_drop(target_index, destination)

    def _on_keyboard_unassign(self, target_index: int) -> None:
        self._focus_target = target_index
        self._on_drop(target_index, None)

    def _column_of(self, target_index: int) -> int | None:
        assert self._grid_state is not None
        for index, column in enumerate(self._grid_state.columns):
            if target_index in column.target_indices:
                return index
        return None

    def _apply_change(self) -> None:
        assert self._grid_state is not None
        self._render()
        # Report the change before the validation result: the edit panel enables Save on a valid result
        # only once it knows there are unsaved changes.
        self.alignments_changed.emit(self._grid_state.to_word_alignments())
        self._validate()

    def _on_confirm(self, column_index: int) -> None:
        if not self._grid_state:
            return
        self._grid_state.confirm(column_index)
        self._apply_change()

    def _on_join(self, column_index: int, direction: int) -> None:
        if not self._grid_state:
            return
        self._grid_state.join(column_index, column_index + direction)
        self._apply_change()

    def _on_split(self, column_index: int) -> None:
        if not self._grid_state:
            return
        self._grid_state.split(column_index)
        self._apply_change()

    def _render(self) -> None:
        self._clear()
        if not self._grid_state:
            return
        for column_index, column_state in enumerate(self._grid_state.columns):
            column = GridColumn(column_state.source_word)
            column.word_dropped.connect(lambda target_index, col=column_index: self._on_drop(target_index, col))
            column.confirm_requested.connect(lambda col=column_index: self._on_confirm(col))
            column.join_requested.connect(lambda direction, col=column_index: self._on_join(col, direction))
            column.split_requested.connect(lambda col=column_index: self._on_split(col))
            for target_index in column_state.target_indices:
                column.add_tag(self._create_tag(target_index))
            self._columns.append(column)
            self._columns_layout.addWidget(column)
        for target_index in self._grid_state.unassigned:
            self._pool.add_tag(self._create_tag(target_index))
        self._restore_focus()

    def _restore_focus(self) -> None:
        if self._focus_target is None:
            return
        for tag in self.findChildren(WordTag):
            if tag.get_target_index() == self._focus_target:
                tag.setFocus()
                break
        self._focus_target = None

    def _clear(self) -> None:
        for column in self._columns:
            self._columns_layout.removeWidget(column)
            column.setParent(None)
            column.deleteLater()
        self._columns.clear()
        for tag in self._pool.get_tags():
            self._pool.remove_tag(tag)

    def _create_tag(self, target_index: int) -> WordTag:
        assert self._grid_state is not None
        tag = WordTag(self._grid_state.target_word(target_index), target_index)
        tag.drag_started.connect(lambda: self._set_drop_zones_visible(True))
        tag.drag_ended.connect(lambda: self._set_drop_zones_visible(False))
        tag.move_requested.connect(lambda direction, index=target_index: self._on_keyboard_move(index, direction))
        tag.unassign_requested.connect(lambda index=target_index: self._on_keyboard_unassign(index))
        return tag

    def _set_drop_zones_visible(self, visible: bool) -> None:
        for column in self._columns:
            column.set_drop_zone_visible(visible)

    def _validate(self) -> bool:
        """Apply the Birkenbihl rules, mark the columns and report the first problem."""
        if not self._grid_state:
            return True
        is_valid, message = self._grid_state.validate()
        columns = self._grid_state.columns
        for index, (column, column_state) in enumerate(zip(self._columns, columns, strict=True)):
            column.set_state(error=column_state.is_empty(), flagged=column_state.is_flagged())
            empty = column_state.is_empty()
            column.set_join_controls(
                join_left=empty and index > 0,
                join_right=empty and index < len(columns) - 1,
                split=column_state.is_joined(),
            )
        text = "" if is_valid else f"⚠ {message}"
        self._error_label.setText(text)
        self.validation_error.emit(text)
        return is_valid
