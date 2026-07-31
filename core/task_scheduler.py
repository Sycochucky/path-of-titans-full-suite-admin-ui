from __future__ import annotations

import re
import subprocess
from pathlib import Path


TIME_RE = re.compile(r"^\d{2}:\d{2}$")
SUBPROCESS_TIMEOUT_SEC = 15


class TaskScheduler:
    @staticmethod
    def _task_command_for_script(path: Path) -> str:
        script = str(path).replace('"', '""')
        return f'cmd.exe /c ""{script}""'

    def _run(self, cmd: list[str]) -> str:
        return subprocess.check_output(
            cmd,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )

    def create_daily_task(self, name: str, command: str, start_time: str) -> str:
        if not TIME_RE.match(start_time):
            raise ValueError("start_time must be HH:MM")
        cmd = [
            "schtasks",
            "/Create",
            "/F",
            "/SC",
            "DAILY",
            "/TN",
            name,
            "/TR",
            command,
            "/ST",
            start_time,
        ]
        return self._run(cmd)

    def create_weekly_task(
        self, name: str, command: str, byday: str, start_time: str
    ) -> str:
        if not TIME_RE.match(start_time):
            raise ValueError("start_time must be HH:MM")
        cmd = [
            "schtasks",
            "/Create",
            "/F",
            "/SC",
            "WEEKLY",
            "/D",
            byday,
            "/TN",
            name,
            "/TR",
            command,
            "/ST",
            start_time,
        ]
        return self._run(cmd)

    def delete_task(self, name: str) -> str:
        return self._run(["schtasks", "/Delete", "/F", "/TN", name])

    def query_task(self, name: str) -> str:
        return self._run(["schtasks", "/Query", "/TN", name, "/V", "/FO", "LIST"])

    def create_nightly_backup_task(
        self, install_dir: str, start_time: str = "03:00"
    ) -> str:
        command = self._task_command_for_script(Path(install_dir) / "Start.bat")
        # We keep this as start.bat by default so host has a safe nightly restart+save point.
        return self.create_daily_task(
            "PathOfTitans-Nightly-Backup", command, start_time
        )

    def create_weekly_update_task(
        self, install_dir: str, day: str = "SUN", start_time: str = "04:00"
    ) -> str:
        command = self._task_command_for_script(Path(install_dir) / "Update.bat")
        return self.create_weekly_task(
            "PathOfTitans-Weekly-Update", command, day, start_time
        )
