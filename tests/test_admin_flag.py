import importlib

import config


def reload_config(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("ADMIN_MODE", raising=False)
    else:
        monkeypatch.setenv("ADMIN_MODE", value)
    return importlib.reload(config)


def test_refresh_button_is_hidden_by_default(monkeypatch):
    assert reload_config(monkeypatch, None).ADMIN_MODE is False
    assert reload_config(monkeypatch, "0").ADMIN_MODE is False


def test_admin_mode_turns_on_with_1(monkeypatch):
    assert reload_config(monkeypatch, "1").ADMIN_MODE is True
    reload_config(monkeypatch, None)  # restore
