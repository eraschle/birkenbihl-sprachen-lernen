"""Qt tests for the settings page: provider list, provider dialog and appearance."""

from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QDialog, QMessageBox
from pytestqt.qtbot import QtBot

from birkenbihl.gui.viewmodels.settings_vm import SettingsViewModel
from birkenbihl.gui.views.settings_view import ProviderDialog, SettingsView
from birkenbihl.models.settings import ProviderConfig
from birkenbihl.services.settings_service import SettingsService

DIALOG = "birkenbihl.gui.views.settings_view.ProviderDialog"
QUESTION = "birkenbihl.gui.views.settings_view.QMessageBox.question"


def _provider(name: str, is_default: bool = False) -> ProviderConfig:
    return ProviderConfig(name=name, provider_type="openai", model="gpt-4o", api_key="k", is_default=is_default)


def _view(qtbot: QtBot, tmp_path: Path, providers: list[ProviderConfig]) -> tuple[SettingsView, SettingsViewModel]:
    service = SettingsService(tmp_path / "settings.yaml")
    service.load_settings()
    viewmodel = SettingsViewModel(service)
    for provider in providers:
        service.get_settings().providers.append(provider)
    view = SettingsView(viewmodel)
    qtbot.addWidget(view)
    return view, viewmodel


class TestProviderDialog:
    def test_name_follows_provider_and_model(self, qtbot: QtBot) -> None:
        dialog = ProviderDialog()
        qtbot.addWidget(dialog)

        dialog.type_combo.setCurrentIndex(dialog.type_combo.findData("anthropic"))
        dialog.model_combo.setCurrentText("claude-x")

        assert dialog.name_edit.text() == f"{dialog.type_combo.currentText()} - claude-x"

    def test_base_url_only_for_openai_compatible(self, qtbot: QtBot) -> None:
        dialog = ProviderDialog()
        qtbot.addWidget(dialog)
        dialog.show()

        dialog.type_combo.setCurrentIndex(dialog.type_combo.findData("openai"))
        assert dialog.base_url_edit.isHidden()
        dialog.type_combo.setCurrentIndex(dialog.type_combo.findData("openai-compatible"))
        assert not dialog.base_url_edit.isHidden()

    def test_missing_api_key_is_shown_inline(self, qtbot: QtBot) -> None:
        dialog = ProviderDialog()
        qtbot.addWidget(dialog)
        dialog.model_combo.setCurrentText("gpt-4o")

        dialog._on_accept()

        assert dialog.result() != QDialog.DialogCode.Accepted
        assert "API-Key" in dialog._error_label.text()
        assert dialog.get_provider() is None

    def test_edit_dialog_returns_changed_provider(self, qtbot: QtBot) -> None:
        dialog = ProviderDialog(_provider("Alt", is_default=True))
        qtbot.addWidget(dialog)
        assert dialog.windowTitle() == "Provider bearbeiten"
        assert dialog.name_edit.text() == "Alt"

        dialog.name_edit.setText("Neu")
        dialog._on_accept()

        provider = dialog.get_provider()
        assert dialog.result() == QDialog.DialogCode.Accepted
        assert provider is not None
        assert (provider.name, provider.model, provider.api_url, provider.is_default) == ("Neu", "gpt-4o", None, True)


class TestSettingsView:
    def test_lists_providers_and_marks_default(self, qtbot: QtBot, tmp_path: Path) -> None:
        view, _ = _view(qtbot, tmp_path, [_provider("A"), _provider("B", is_default=True)])

        assert [view.provider_list.item(i).text() for i in range(2)] == ["A", "B  ·  Standard"]
        assert not view.edit_btn.isEnabled()
        view.provider_list.setCurrentRow(0)
        assert view.edit_btn.isEnabled()
        assert view.delete_btn.isEnabled()

    def test_add_provider_through_dialog(self, qtbot: QtBot, tmp_path: Path) -> None:
        view, viewmodel = _view(qtbot, tmp_path, [])

        with patch(DIALOG) as dialog_class:
            dialog_class.return_value.exec.return_value = QDialog.DialogCode.Accepted
            dialog_class.return_value.get_provider.return_value = _provider("Neu")
            view.add_btn.click()

        assert [p.name for p in viewmodel.providers] == ["Neu"]
        assert view.provider_list.count() == 1

    def test_edit_and_set_default(self, qtbot: QtBot, tmp_path: Path) -> None:
        view, viewmodel = _view(qtbot, tmp_path, [_provider("A", is_default=True), _provider("B")])
        view.provider_list.setCurrentRow(1)

        with patch(DIALOG) as dialog_class:
            dialog_class.return_value.exec.return_value = QDialog.DialogCode.Accepted
            dialog_class.return_value.get_provider.return_value = _provider("B2")
            view.edit_btn.click()
        view.set_default_btn.click()

        assert [(p.name, p.is_default) for p in viewmodel.providers] == [("A", False), ("B2", True)]
        assert view.provider_list.item(1).text() == "B2  ·  Standard"

    def test_delete_asks_and_notifies(self, qtbot: QtBot, tmp_path: Path) -> None:
        view, viewmodel = _view(qtbot, tmp_path, [_provider("A"), _provider("B")])
        view.provider_list.setCurrentRow(0)

        with patch(QUESTION, return_value=QMessageBox.StandardButton.No):
            view.delete_btn.click()
        assert [p.name for p in viewmodel.providers] == ["A", "B"]

        with patch(QUESTION, return_value=QMessageBox.StandardButton.Yes), qtbot.waitSignal(view.notification) as got:
            view.delete_btn.click()
        assert [p.name for p in viewmodel.providers] == ["B"]
        assert got.args is not None
        assert "«A»" in got.args[0].text

    def test_appearance_change_reaches_viewmodel(self, qtbot: QtBot, tmp_path: Path) -> None:
        view, viewmodel = _view(qtbot, tmp_path, [])
        assert view._appearance_combo.currentData() == "auto"

        with qtbot.waitSignal(viewmodel.appearance_changed) as got:
            view._appearance_combo.setCurrentIndex(view._appearance_combo.findData("dark"))

        assert got.args == ["dark"]
        assert viewmodel.appearance == "dark"

    def test_target_language_is_saved(self, qtbot: QtBot, tmp_path: Path) -> None:
        view, viewmodel = _view(qtbot, tmp_path, [])

        view._language_combo.set_language("en")
        viewmodel.save_settings()

        assert SettingsService(tmp_path / "settings.yaml").load_settings().target_language == "en"
