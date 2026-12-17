"""Qt tests for the read-only interlinear word blocks."""

from PySide6.QtWidgets import QLabel
from pytestqt.qtbot import QtBot

from birkenbihl.gui.widgets.interleaved_grid import InterleavedGridReadOnly
from birkenbihl.models.alignment import align_word_pairs
from birkenbihl.models.translation import Sentence


def test_one_block_per_alignment_in_source_order(qtbot: QtBot) -> None:
    grid = InterleavedGridReadOnly()
    qtbot.addWidget(grid)
    pairs = [("Yo", "Ich"), ("te", "dich"), ("extrañaré", "vermissen-werde")]

    grid.build_grid(align_word_pairs("Yo te extrañaré", "Ich werde dich vermissen", pairs))

    sources = [block.findChildren(QLabel)[0].text() for block in grid.blocks()]
    assert sources == ["Yo", "te", "extrañaré"]


def test_flagged_alignment_gets_warning_tone(qtbot: QtBot) -> None:
    grid = InterleavedGridReadOnly()
    qtbot.addWidget(grid)
    pairs = [("Yo", "Ich"), ("te", "dich"), ("extrañaré", "vermissen-wird")]  # "wird" is not in the translation

    grid.build_grid(align_word_pairs("Yo te extrañaré", "Ich werde dich vermissen", pairs))

    target_labels = [block.findChildren(QLabel)[1] for block in grid.blocks()]
    assert [label.property("tone") for label in target_labels] == [None, None, "warning"]


def test_sentence_without_alignments_shows_a_hint(qtbot: QtBot) -> None:
    grid = InterleavedGridReadOnly()
    qtbot.addWidget(grid)

    grid.build_grid(Sentence(source_text="Hola", natural_translation="", word_alignments=[]))

    assert grid.blocks() == []
    assert grid._layout.count() == 1
