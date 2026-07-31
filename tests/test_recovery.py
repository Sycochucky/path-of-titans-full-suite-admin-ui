from pathlib import Path

from core.recovery import RecoveryManager


def _tasklist_row(pid: int) -> str:
    return f'"PathOfTitansServer-Win64-Shipping.exe","{pid}","Console","1","10,000 K"\n'


def test_terminate_conflicting_processes_kills_matching_install(
    monkeypatch, tmp_path: Path
):
    install = tmp_path / "install"
    exe = (
        install
        / "PathOfTitans"
        / "Binaries"
        / "Win64"
        / "PathOfTitansServer-Win64-Shipping.exe"
    ).resolve()
    calls: list[list[str]] = []

    def fake_check_output(cmd, **_kwargs):
        calls.append(cmd)
        if cmd[0] == "tasklist":
            return _tasklist_row(1234)
        if cmd[0] == "wmic":
            return f"ExecutablePath={exe}\n"
        if cmd[0] == "taskkill":
            return "SUCCESS"
        raise AssertionError(f"unexpected command: {cmd}")

    monkeypatch.setattr("subprocess.check_output", fake_check_output)
    killed = RecoveryManager().terminate_conflicting_server_processes(str(install))
    assert killed == [1234]
    assert ["taskkill", "/PID", "1234", "/F"] in calls


def test_terminate_conflicting_processes_does_not_use_global_image_kill(
    monkeypatch, tmp_path: Path
):
    install = tmp_path / "install"
    foreign_exe = (
        tmp_path
        / "other"
        / "PathOfTitans"
        / "Binaries"
        / "Win64"
        / "PathOfTitansServer-Win64-Shipping.exe"
    ).resolve()
    calls: list[list[str]] = []

    def fake_check_output(cmd, **_kwargs):
        calls.append(cmd)
        if cmd[0] == "tasklist":
            return _tasklist_row(4321)
        if cmd[0] == "wmic":
            return f"ExecutablePath={foreign_exe}\n"
        if cmd[0] == "taskkill":
            return "SUCCESS"
        raise AssertionError(f"unexpected command: {cmd}")

    monkeypatch.setattr("subprocess.check_output", fake_check_output)
    killed = RecoveryManager().terminate_conflicting_server_processes(str(install))
    assert killed == []
    assert not any(cmd[:2] == ["taskkill", "/F"] for cmd in calls)
    assert not any("/IM" in cmd for cmd in calls)
