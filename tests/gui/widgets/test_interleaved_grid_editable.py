"""Qt tests for the drag&drop alignment editor widget."""

from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot

from birkenbihl.gui.widgets.interleaved_grid_editable import InterleavedGridEditable
from birkenbihl.models.alignment import align_word_pairs
from birkenbihl.models.translation import AlignmentStatus


def _editor(qtbot: QtBot, pairs: list[tuple[str, str]]) -> InterleavedGridEditable:
    editor = InterleavedGridEditable()
    qtbot.addWidget(editor)
    editor.build_grid(align_word_pairs("Yo te extrañaré", "Ich werde dich vermissen", pairs))
    return editor


def _column_words(editor: InterleavedGridEditable) -> list[list[str]]:
    return [[tag.get_word() for tag in column.get_tags()] for column in editor._columns]


CORRECT = [("Yo", "Ich"), ("te", "dich"), ("extrañaré", "vermissen-werde")]


class TestInterleavedGridEditable:
    def test_renders_one_column_per_source_word(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)

        assert _column_words(editor) == [["Ich"], ["dich"], ["vermissen", "werde"]]
        assert editor._pool.is_empty()
        assert editor._error_label.text() == ""

    def test_tags_carry_target_positions(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)

        assert [tag.get_target_index() for tag in editor._columns[2].get_tags()] == [3, 1]

    def test_drop_into_column_moves_word_and_emits_alignments(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)

        with qtbot.waitSignal(editor.alignments_changed, timeout=1000) as blocker:
            editor._columns[1].word_dropped.emit(1)  # "werde" onto te

        assert _column_words(editor) == [["Ich"], ["dich", "werde"], ["vermissen"]]
        assert blocker.args is not None
        alignments = blocker.args[0]
        assert alignments[1].target_indices == [2, 1]
        assert alignments[1].status == AlignmentStatus.CONFIRMED

    def test_drop_into_pool_reports_missing_word(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)

        with qtbot.waitSignal(editor.validation_error, timeout=1000) as blocker:
            editor._pool.word_dropped.emit(1)

        assert [tag.get_word() for tag in editor._pool.get_tags()] == ["werde"]
        assert blocker.args is not None
        assert "Fehlende Wörter: werde" in blocker.args[0]

    def test_empty_column_gets_error_style(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)

        editor._columns[0].word_dropped.emit(2)  # "dich" away from te

        assert editor._columns[1].state() == "error"

    def test_flagged_column_is_highlighted_and_fixed_by_drop(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, [("Yo", "Ich"), ("te", "dir"), ("extrañaré", "vermissen-werde")])
        assert editor._columns[1].state() == "error"  # flagged and empty: error wins
        assert [tag.get_word() for tag in editor._pool.get_tags()] == ["dich"]

        editor._columns[1].word_dropped.emit(2)

        assert editor._columns[1].state() == "normal"
        assert editor._error_label.text() == ""

    def test_flagged_column_with_word_is_orange(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, [("Yo", "Ich"), ("te", "dich"), ("extrañaré", "vermissen-wird")])

        assert editor._columns[2].state() == "flagged"
        assert not editor._columns[2]._badge.isHidden()

    def test_confirm_button_only_on_flagged_columns_with_a_word(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, [("Yo", "Ich"), ("te", "dich"), ("extrañaré", "vermissen-werde-wird")])

        hidden = [column._confirm_button.isHidden() for column in editor._columns]

        assert hidden == [True, True, False]

    def test_flagged_and_empty_column_has_no_confirm_button(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, [("Yo", "Ich"), ("te", "dir"), ("extrañaré", "vermissen-werde")])

        assert editor._columns[1]._confirm_button.isHidden()

    def test_confirm_clears_flag_and_emits_alignments(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, [("Yo", "Ich"), ("te", "dich"), ("extrañaré", "vermissen-werde-wird")])

        with qtbot.waitSignal(editor.alignments_changed, timeout=1000) as blocker:
            editor._columns[2]._confirm_button.click()

        assert blocker.args is not None
        assert blocker.args[0][2].status == AlignmentStatus.CONFIRMED
        assert editor._columns[2].state() == "normal"
        assert editor._columns[2]._confirm_button.isHidden()


def _station_editor(qtbot: QtBot) -> InterleavedGridEditable:
    editor = InterleavedGridEditable()
    qtbot.addWidget(editor)
    pairs = [("Dónde", "Wo"), ("está", "ist"), ("la", "der"), ("estación", "Bahnhof")]
    editor.build_grid(align_word_pairs("¿Dónde está la estación de tren?", "Wo ist der Bahnhof?", pairs))
    return editor


def _headers(editor: InterleavedGridEditable) -> list[str]:
    return [column._source_word for column in editor._columns]


class TestJoinSourceWords:
    def test_join_buttons_only_on_empty_columns(self, qtbot: QtBot) -> None:
        editor = _station_editor(qtbot)

        left = [not column._join_left_button.isHidden() for column in editor._columns]
        right = [not column._join_right_button.isHidden() for column in editor._columns]

        assert left == [False, False, False, False, True, True]
        assert right == [False, False, False, False, True, False]  # last column has no right neighbour

    def test_joining_makes_the_sentence_valid(self, qtbot: QtBot) -> None:
        editor = _station_editor(qtbot)

        editor._columns[4]._join_left_button.click()  # "de" joins "estación"
        editor._columns[4]._join_left_button.click()  # "tren" joins "estación-de"

        assert _headers(editor) == ["Dónde", "está", "la", "estación-de-tren"]
        assert editor._error_label.text() == ""
        assert not editor._columns[3]._split_button.isHidden()

    def test_join_emits_alignments_with_the_source_group(self, qtbot: QtBot) -> None:
        editor = _station_editor(qtbot)

        with qtbot.waitSignal(editor.alignments_changed, timeout=1000) as blocker:
            editor._columns[5]._join_left_button.click()  # "tren" joins "de"

        assert blocker.args is not None
        assert [a.source_indices for a in blocker.args[0]][-1] == [4, 5]

    def test_split_undoes_a_join(self, qtbot: QtBot) -> None:
        editor = _station_editor(qtbot)
        editor._columns[4]._join_left_button.click()

        editor._columns[3]._split_button.click()

        assert _headers(editor) == ["Dónde", "está", "la", "estación", "de", "tren"]


class TestKeyboardMoves:
    def test_right_arrow_moves_a_focused_word_to_the_next_column(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)
        werde = editor._columns[2].get_tags()[1]

        qtbot.keyClick(werde, Qt.Key.Key_Left)

        assert _column_words(editor) == [["Ich"], ["dich", "werde"], ["vermissen"]]

    def test_delete_puts_the_word_back_into_the_pool(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, CORRECT)

        qtbot.keyClick(editor._columns[0].get_tags()[0], Qt.Key.Key_Delete)

        assert [tag.get_word() for tag in editor._pool.get_tags()] == ["Ich"]
        assert "Fehlende Wörter: Ich" in editor._error_label.text()

    def test_right_arrow_from_the_pool_fills_the_first_column(self, qtbot: QtBot) -> None:
        editor = _editor(qtbot, [("Yo", "Ich"), ("te", "dir"), ("extrañaré", "vermissen-werde")])

        qtbot.keyClick(editor._pool.get_tags()[0], Qt.Key.Key_Right)  # "dich"

        assert _column_words(editor)[0] == ["Ich", "dich"]
