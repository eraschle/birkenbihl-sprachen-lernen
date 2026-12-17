"""Pytest configuration and fixtures.

Qt log capture is off (``--no-qt-log`` in pytest.ini): the FFmpeg media backend logs from its own thread,
and pytest-qt's Python message handler is then called without the GIL, which segfaults the test run.
"""

import sys

import pytest
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Provide the QApplication instance for Qt tests (never quit; other tests reuse it)."""
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(sys.argv)
    return app


@pytest.fixture
def qtbot(qapp: QApplication, request: pytest.FixtureRequest) -> QtBot:
    """Provide qtbot fixture with qapp dependency."""
    return QtBot(request)
