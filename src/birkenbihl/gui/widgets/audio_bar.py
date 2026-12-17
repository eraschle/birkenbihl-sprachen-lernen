"""Player bar for the listening phase: play the sentence or the whole text, loop it, pick a tempo, save a file.

Audio is generated in the background (the first Piper use per language also downloads a voice), cached by
AudioService and can be saved as a file for listening outside the app. The bar sits at the bottom of the main
window and stays while the user reads or edits; Space toggles playback.
"""

import re
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QAction
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QToolButton,
    QWidget,
)

from birkenbihl.gui.models.app_state import AppState
from birkenbihl.gui.models.notice import Notice
from birkenbihl.gui.styles import theme
from birkenbihl.gui.styles.tokens import Spacing
from birkenbihl.gui.utils.async_helper import AsyncWorker
from birkenbihl.services.audio_service import AudioService

AudioJob = Callable[[], Path]

SPEEDS = [("0,7×", 0.7, "Sehr langsam"), ("0,85×", 0.85, "Langsam"), ("1×", 1.0, "Normal")]


class AudioBar(QFrame):
    notification = Signal(object)  # Notice
    playing_changed = Signal(object)  # index of the sentence being spoken, or None

    def __init__(self, audio_service: AudioService, state: AppState, parent: QWidget | None = None):
        super().__init__(parent)
        self._service = audio_service
        self._state = state
        self._worker: AsyncWorker | None = None
        self._playing_sentence: int | None = None
        self._player = QMediaPlayer(self)
        self._player.setAudioOutput(QAudioOutput(self))
        self._player.playbackStateChanged.connect(self._on_playback_state)
        self._play_sentence_button = self._button("▶  Satz", "Den gewählten Satz anhören (Leertaste)")
        self._play_text_button = self._button("▶  Ganzer Text", "Alle Sätze nacheinander anhören")
        self._stop_button = self._button("⏹", "Stopp")
        self._repeat_button = self._toggle("🔁  Wiederholen", "Endlos wiederholen, wie es die Methode empfiehlt")
        self._repeat_button.setChecked(True)
        self._speed_group = QButtonGroup(self)
        self._more_button = QToolButton()
        self._save_sentence_action = QAction("Satz als Audiodatei speichern…", self)
        self._save_text_action = QAction("Ganzen Text als Audiodatei speichern…", self)
        self._status = QLabel()
        self._init_layout()
        self._connect_signals()

    def _init_layout(self) -> None:
        self.setObjectName(theme.AUDIO_BAR_OBJECT_NAME)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(Spacing.LG, Spacing.SM, Spacing.LG, Spacing.SM)
        layout.setSpacing(Spacing.SM)
        theme.set_role(self._play_sentence_button, "primary")
        layout.addWidget(self._play_sentence_button)
        layout.addWidget(self._play_text_button)
        layout.addWidget(self._stop_button)
        layout.addSpacing(Spacing.MD)
        layout.addWidget(self._repeat_button)
        layout.addSpacing(Spacing.MD)
        tempo = QLabel("Tempo")
        theme.set_role(tempo, "muted")
        layout.addWidget(tempo)
        for label, speed, tooltip in SPEEDS:
            button = self._toggle(label, f"{tooltip} ({label})")
            button.setProperty("speed", speed)
            self._speed_group.addButton(button)
            layout.addWidget(button)
        self._select_speed_button(self._service.speech_speed)
        layout.addSpacing(Spacing.MD)
        theme.set_role(self._status, "small")
        layout.addWidget(self._status, stretch=1)
        self._more_button.setText("⋯")
        self._more_button.setToolTip("Mehr")
        self._more_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self._more_button)
        menu.addAction(self._save_sentence_action)
        menu.addAction(self._save_text_action)
        self._more_button.setMenu(menu)
        layout.addWidget(self._more_button)

    def _connect_signals(self) -> None:
        self._play_sentence_button.clicked.connect(self.play_sentence)
        self._play_text_button.clicked.connect(self.play_text)
        self._stop_button.clicked.connect(self._player.stop)
        self._speed_group.buttonClicked.connect(self._on_speed_clicked)
        self._save_sentence_action.triggered.connect(lambda: self._save(self._sentence_job()))
        self._save_text_action.triggered.connect(lambda: self._save(self._text_job(), whole=True))

    def _button(self, text: str, tooltip: str) -> QPushButton:
        button = QPushButton(text)
        button.setToolTip(tooltip)
        return button

    def _toggle(self, text: str, tooltip: str) -> QToolButton:
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tooltip)
        button.setCheckable(True)
        return button

    def current_speed(self) -> float:
        checked = self._speed_group.checkedButton()
        return float(checked.property("speed")) if checked else 1.0

    def set_speed(self, speed: float) -> None:
        """Choose a tempo preset as if the user clicked it."""
        for button in self._speed_group.buttons():
            if button.property("speed") == speed:
                button.click()
                return

    def _select_speed_button(self, speed: float) -> None:
        nearest = min(SPEEDS, key=lambda item: abs(item[1] - speed))[1]
        for button in self._speed_group.buttons():
            button.setChecked(button.property("speed") == nearest)

    def _on_speed_clicked(self) -> None:
        self._service.set_speech_speed(self.current_speed())
        self._player.stop()
        self._status.setText("Tempo geändert – zum Anhören erneut ▶ drücken")

    def play_sentence(self) -> None:
        if self._state.selected_translation is None:
            return
        index = self._state.selected_sentence_index
        self._run(self._sentence_job(), lambda path: self._play(path, index))

    def play_text(self) -> None:
        if self._state.selected_translation is None:
            return
        self._run(self._text_job(), lambda path: self._play(path, None))

    def toggle_playback(self) -> None:
        """Space: pause when playing, resume when paused, otherwise play the selected sentence."""
        if not self.isVisible():
            return
        state = self._player.playbackState()
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        elif state == QMediaPlayer.PlaybackState.PausedState:
            self._player.play()
        else:
            self.play_sentence()

    def _sentence_job(self) -> AudioJob:
        translation = self._state.selected_translation
        if translation is None:
            raise RuntimeError("No translation selected")
        sentence = translation.sentences[self._state.selected_sentence_index]
        return lambda: self._service.sentence_audio(sentence, translation)

    def _text_job(self) -> AudioJob:
        translation = self._state.selected_translation
        if translation is None:
            raise RuntimeError("No translation selected")
        return lambda: self._service.text_audio(translation)

    def _run(self, job: AudioJob, on_ready: Callable[[Path], None]) -> None:
        """Generate audio in the background, then hand the file to on_ready."""
        if self._worker is not None:
            return
        self._set_busy(True)
        self._worker = AsyncWorker(job)
        self._worker.task_completed.connect(lambda path: self._finish(on_ready, path))
        self._worker.task_failed.connect(self._fail)
        self._worker.start()

    def _finish(self, on_ready: Callable[[Path], None], path: object) -> None:
        self._worker = None
        self._set_busy(False)
        assert isinstance(path, Path)
        on_ready(path)

    def _fail(self, message: str) -> None:
        self._worker = None
        self._set_busy(False)
        self._status.setText(f"⚠ {message}")
        self.notification.emit(Notice(message))

    def _play(self, path: Path, sentence_index: int | None) -> None:
        loops = QMediaPlayer.Loops.Infinite if self._repeat_button.isChecked() else QMediaPlayer.Loops.Once
        self._playing_sentence = sentence_index
        self._player.setLoops(loops)
        self._player.setSource(QUrl.fromLocalFile(str(path)))
        self._player.play()

    def _on_playback_state(self, state: QMediaPlayer.PlaybackState) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.playing_changed.emit(self._playing_sentence if playing else None)

    def _save(self, job: AudioJob, whole: bool = False) -> None:
        self._run(job, lambda path: self._save_file(path, whole))

    def _save_file(self, path: Path, whole: bool) -> None:
        suggested = str(Path.home() / self._default_name(path, whole))
        target, _ = QFileDialog.getSaveFileName(self, "Audio speichern", suggested, f"Audio (*{path.suffix})")
        if target:
            saved = self._service.save_as(path, Path(target))
            self._status.setText(f"Gespeichert: {saved}")
            self.notification.emit(Notice(f"Audio gespeichert: {saved.name}"))

    def _default_name(self, path: Path, whole: bool) -> str:
        translation = self._state.selected_translation
        title = re.sub(r"[^\w\- ]", "", translation.title if translation else "") or "Birkenbihl"
        part = "" if whole else f" - Satz {self._state.selected_sentence_index + 1}"
        return f"{title}{part}{path.suffix}"

    def _set_busy(self, busy: bool) -> None:
        self._status.setText("Erzeuge Audio …" if busy else "")
        for widget in (self._play_sentence_button, self._play_text_button, self._more_button):
            widget.setEnabled(not busy)
        for button in self._speed_group.buttons():
            button.setEnabled(not busy)
