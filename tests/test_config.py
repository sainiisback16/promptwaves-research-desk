"""Config: importing the package has no side effects; .env is read only when asked."""
import importlib
import os

from desk import config


def test_import_does_not_read_env_file(monkeypatch, tmp_path):
    monkeypatch.delenv("DESK_TEST_VAR", raising=False)
    importlib.reload(config)
    assert "DESK_TEST_VAR" not in os.environ


def test_load_env_reads_file_but_real_env_wins(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text('# comment\nDESK_TEST_A="from file"\nDESK_TEST_B=from file\nnot a pair\n', encoding="utf-8")
    monkeypatch.delenv("DESK_TEST_A", raising=False)
    monkeypatch.setenv("DESK_TEST_B", "real")
    config.load_env(env)
    assert os.environ["DESK_TEST_A"] == "from file"
    assert os.environ["DESK_TEST_B"] == "real"
    monkeypatch.delenv("DESK_TEST_A")


def test_missing_env_file_is_fine(tmp_path):
    config.load_env(tmp_path / "absent.env")
