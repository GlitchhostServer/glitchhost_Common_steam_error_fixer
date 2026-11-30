import sys

import pytest

from steamcachefix import linux_install as li


def test_parse_version():
    assert li.parse_version("1.2.3") == (1, 2, 3)
    assert li.parse_version("v0.10.0") == (0, 10, 0)
    assert li.parse_version("dev") is None
    assert li.parse_version(None) is None
    assert li.parse_version("0.1.10") > li.parse_version("0.1.9")  # nicht als Text vergleichen


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setattr(li, "_refresh_caches", lambda: None)
    return tmp_path


def _fake_install(home, monkeypatch, version):
    monkeypatch.setattr(li, "current_version", lambda: version)
    exe = home / "prog"
    exe.write_text("#!/bin/sh\n")
    li.install(source=exe, icons=home / "no-icons")


def test_install_writes_files_and_version(home, monkeypatch):
    _fake_install(home, monkeypatch, "1.0.0")
    assert li.target_bin().exists() and li.desktop_file().exists()
    assert li.installed_version() == "1.0.0"
    assert 'Exec="' in li.desktop_file().read_text()


@pytest.mark.parametrize(
    "installed,running,expected",
    [("1.0.0", "1.0.1", True), ("1.0.9", "1.0.10", True),
     ("1.0.1", "1.0.1", False), ("1.0.5", "1.0.1", False), ("1.0.0", "dev", False)],
)
def test_needs_update(home, monkeypatch, installed, running, expected):
    _fake_install(home, monkeypatch, installed)
    monkeypatch.setattr(li, "current_version", lambda: running)
    assert li.needs_update() is expected


def test_old_install_without_version_file_is_updated(home, monkeypatch):
    _fake_install(home, monkeypatch, "1.0.0")
    li.version_file().unlink()
    monkeypatch.setattr(li, "current_version", lambda: "1.0.1")
    assert li.needs_update() is True


def test_offer_install_auto_updates_without_asking(home, monkeypatch):
    _fake_install(home, monkeypatch, "1.0.0")
    monkeypatch.setattr(li, "current_version", lambda: "1.0.1")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(li, "running_from_target", lambda: False)
    calls = []
    monkeypatch.setattr(li, "install", lambda: calls.append("install") or li.target_bin())
    monkeypatch.setattr(li, "restart", lambda p: calls.append("restart"))
    assert li.offer_install() is True  # kein Dialog nötig (sonst würde der Test hängen/fehlschlagen)
    assert calls == ["install", "restart"]


def test_offer_install_same_version_does_nothing(home, monkeypatch):
    _fake_install(home, monkeypatch, "1.0.1")
    monkeypatch.setattr(li, "current_version", lambda: "1.0.1")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(li, "running_from_target", lambda: False)
    assert li.offer_install() is False
