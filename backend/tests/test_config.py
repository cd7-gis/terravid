from pathlib import Path

from config import PROJECT_ROOT, Settings


def test_sqlite_default_is_absolute_and_independent_of_cwd(monkeypatch, tmp_path):
    monkeypatch.delenv("SQLITE_PATH", raising=False)
    settings = Settings(_env_file=None)
    monkeypatch.chdir(tmp_path)
    assert settings.sqlite_file == (PROJECT_ROOT / "terravid.sqlite3").resolve()


def test_sqlite_path_supports_explicit_relative_and_absolute_values(monkeypatch, tmp_path):
    relative = "data/custom.sqlite3"
    monkeypatch.setenv("SQLITE_PATH", relative)
    assert Settings(_env_file=None).sqlite_file == (PROJECT_ROOT / relative).resolve()
    absolute = (tmp_path / "custom.sqlite3").resolve()
    monkeypatch.setenv("SQLITE_PATH", str(absolute))
    assert Settings(_env_file=None).sqlite_file == absolute


def test_sqlite_info_is_read_only_diagnostic(monkeypatch):
    monkeypatch.delenv("SQLITE_PATH", raising=False)
    info = Settings(_env_file=None).get_sqlite_info()
    assert info["absolute_path"] == str((PROJECT_ROOT / "terravid.sqlite3").resolve())
    assert set(info) == {"configured_path", "absolute_path", "exists"}
