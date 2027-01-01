import os

from app import load_environment


def test_neon_env_local(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    (tmp_path / ".env.local").write_text("DATABASE_URL=postgresql://test@localhost/example\n")
    load_environment(tmp_path)
    assert os.environ["DATABASE_URL"] == "postgresql://test@localhost/example"


def test_host_env_overrides_file(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "from-host")
    (tmp_path / ".env").write_text("DATABASE_URL=from-file\n")
    (tmp_path / ".env.local").write_text("DATABASE_URL=from-local-file\n")
    load_environment(tmp_path)
    assert os.environ["DATABASE_URL"] == "from-host"


def test_existing_env_precedes_local(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    (tmp_path / ".env").write_text("DATABASE_URL=from-file\n")
    (tmp_path / ".env.local").write_text("DATABASE_URL=from-local-file\n")
    load_environment(tmp_path)
    assert os.environ["DATABASE_URL"] == "from-file"
