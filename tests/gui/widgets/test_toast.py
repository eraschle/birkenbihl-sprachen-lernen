"""Qt tests for the toast notification."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from birkenbihl.gui.widgets.toast import Toast


def _toast(qtbot: QtBot) -> tuple[Toast, QWidget]:
    parent = QWidget()
    parent.resize(800, 600)
    qtbot.addWidget(parent)
    parent.show()
    return Toast(parent), parent


def test_plain_message_hides_on_its_own(qtbot: QtBot) -> None:
    toast, _parent = _toast(qtbot)

    toast.show_message("Gespeichert")

    assert toast.isVisible()
    assert toast._label.text() == "Gespeichert"
    assert toast._action_button.isHidden()
    assert toast._timer.isActive()


def test_message_with_action_waits_and_runs_it(qtbot: QtBot) -> None:
    toast, _parent = _toast(qtbot)
    calls: list[str] = []

    toast.show_message("Gespeichert", "Rückgängig", lambda: calls.append("undo"))

    assert not toast._timer.isActive()
    assert toast._action_button.text() == "Rückgängig"
    toast._action_button.click()
    assert calls == ["undo"]
    assert not toast.isVisible()


def test_close_button_and_escape_hide(qtbot: QtBot) -> None:
    toast, _parent = _toast(qtbot)

    toast.show_message("Hinweis", "OK", None)
    toast._close_button.click()
    assert not toast.isVisible()

    toast.show_message("Hinweis", "OK", None)
    qtbot.keyClick(toast, Qt.Key.Key_Escape)
    assert not toast.isVisible()


def test_toast_follows_parent_resize(qtbot: QtBot) -> None:
    toast, parent = _toast(qtbot)
    toast.show_message("Hinweis")
    before = toast.pos()

    parent.resize(1000, 700)

    assert toast.pos() != before
    assert toast.geometry().bottom() < parent.height()
