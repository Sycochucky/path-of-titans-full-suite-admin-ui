import pytest

from core.rcon_client import run_mcrcon


def test_run_mcrcon_requires_existing_executable(tmp_path):
    with pytest.raises(FileNotFoundError):
        run_mcrcon(str(tmp_path / "missing.exe"), "127.0.0.1", 27015, "pw", "help", timeout_sec=1)


def test_run_mcrcon_validates_required_fields(tmp_path):
    exe = tmp_path / "mcrcon.exe"
    exe.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        run_mcrcon(str(exe), "", 27015, "pw", "help", timeout_sec=1)
    with pytest.raises(ValueError):
        run_mcrcon(str(exe), "127.0.0.1", 27015, "", "help", timeout_sec=1)
    with pytest.raises(ValueError):
        run_mcrcon(str(exe), "127.0.0.1", 27015, "pw", "", timeout_sec=1)
    with pytest.raises(ValueError):
        run_mcrcon(str(exe), "127.0.0.1", 70000, "pw", "help", timeout_sec=1)
