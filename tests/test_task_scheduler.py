from pathlib import Path

from core.task_scheduler import TaskScheduler


def test_task_command_for_script_quotes_path_with_spaces(tmp_path: Path):
    script = tmp_path / "Path With Space" / "Start.bat"
    command = TaskScheduler._task_command_for_script(script)
    assert command.startswith('cmd.exe /c ""')
    assert command.endswith('""')
    assert "Start.bat" in command


def test_create_nightly_backup_task_uses_wrapped_command(monkeypatch):
    scheduler = TaskScheduler()
    captured: list[list[str]] = []

    def fake_run(cmd: list[str]) -> str:
        captured.append(cmd)
        return "ok"

    monkeypatch.setattr(scheduler, "_run", fake_run)
    out = scheduler.create_nightly_backup_task(
        r"C:\Servers\PoT Main", start_time="03:15"
    )
    assert out == "ok"
    assert captured
    cmd = captured[0]
    assert "/TR" in cmd
    tr_value = cmd[cmd.index("/TR") + 1]
    assert tr_value.startswith('cmd.exe /c ""')
    assert tr_value.endswith('""')
    assert "Start.bat" in tr_value
