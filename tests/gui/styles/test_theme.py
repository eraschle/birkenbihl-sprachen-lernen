"""Tests for the design system: tokens drive palette and stylesheet, appearance switches both."""

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication, QLabel
from pytestqt.qtbot import QtBot

from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.stylesheet import build_stylesheet
from birkenbihl.gui.styles.tokens import DARK, LIGHT


def test_stylesheet_contains_every_colour_role_of_the_scheme() -> None:
    sheet = build_stylesheet(LIGHT)

    assert LIGHT.accent in sheet
    assert LIGHT.warning in sheet
    assert "{{" not in sheet  # every placeholder filled
    assert "}}" not in sheet


def test_apply_dark_changes_palette_and_stylesheet(qapp: QApplication) -> None:
    manager = theme.ThemeManager(qapp)

    manager.apply("dark")

    assert qapp.palette().color(QPalette.ColorRole.Window).name() == DARK.window
    assert DARK.card in qapp.styleSheet()
    manager.apply("light")
    assert qapp.palette().color(QPalette.ColorRole.Window).name() == LIGHT.window


def test_set_state_changes_the_property(qtbot: QtBot) -> None:
    label = QLabel()
    qtbot.addWidget(label)

    theme.set_state(label, "state", "flagged")
    theme.set_state(label, "state", "flagged")

    assert label.property("state") == "flagged"
