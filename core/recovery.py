from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable
import csv
import io

from core.config_model import ServerConfig


class RecoveryManager:
    def terminate_conflicting_server_processes(self, install_dir: str) -> list[int]:
        install = str(Path(install_dir).resolve()).lower()
        killed: list[int] = []
        # Avoid PowerShell/CIM process enumeration because AV tools may block it as behavioral script abuse.
        # Use tasklist (CSV) + taskkill with PID targeting instead.
        try:
            out = subprocess.check_output(
                [
                    "tasklist",
                    "/FO",
                    "CSV",
                    "/NH",
                    "/FI",
                    "IMAGENAME eq PathOfTitansServer-Win64-Shipping.exe",
                ],
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except Exception:
            return []
        reader = csv.reader(io.StringIO(out))
        saw_server_proc = False
        for row in reader:
            if len(row) < 2:
                continue
            image = row[0].strip().strip('"').lower()
            pid_text = row[1].strip().strip('"')
            if image != "pathoftitansserver-win64-shipping.exe":
                continue
            saw_server_proc = True
            if not pid_text.isdigit():
                continue
            pid = int(pid_text)
            try:
                cmdline = subprocess.check_output(
                    [
                        "wmic",
                        "process",
                        "where",
                        f"processid={pid}",
                        "get",
                        "ExecutablePath",
                        "/value",
                    ],
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                exe_path = ""
                for line in cmdline.splitlines():
                    if line.startswith("ExecutablePath="):
                        exe_path = line.split("=", 1)[1].strip()
                        break
                if exe_path and exe_path.lower().startswith(install):
                    subprocess.check_output(
                        ["taskkill", "/PID", str(pid), "/F"],
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    killed.append(pid)
            except Exception:
                continue
        if saw_server_proc and not killed:
            try:
                subprocess.check_output(
                    ["taskkill", "/F", "/IM", "PathOfTitansServer-Win64-Shipping.exe"],
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
            except Exception:
                pass
        return killed

    def cleanup_stale_lock_files(self, install_dir: str) -> list[Path]:
        saved = Path(install_dir) / "PathOfTitans" / "Saved"
        targets = [saved / "UnsafeShutdown.tmp"]
        sentry = saved / "sentry-db"
        if sentry.exists():
            targets.extend(sentry.glob("*.run.lock"))
        removed: list[Path] = []
        for file in targets:
            try:
                if file.exists():
                    file.unlink()
                    removed.append(file)
            except Exception:
                continue
        return removed

    def pre_start_self_heal(self, install_dir: str, log: Callable[[str, str], None] | None = None) -> None:
        try:
            ids = self.terminate_conflicting_server_processes(install_dir)
            if ids and log:
                log("warn", f"[self-heal] stopped conflicting server process IDs: {','.join(map(str, ids))}")
        except Exception as exc:
            if log:
                log("warn", f"[self-heal] process cleanup skipped: {exc}")
        removed = self.cleanup_stale_lock_files(install_dir)
        if log:
            for item in removed:
                log("warn", f"[self-heal] removed stale lock file: {item}")

    def clear_server_map(self, cfg: ServerConfig) -> bool:
        if not cfg.server_map:
            return False
        cfg.server_map = ""
        return True

    def detect_issue(self, line: str) -> str:
        low = line.lower()
        if "authresult != success" in low:
            return "auth_failed"
        if "travel url invalid" in low:
            return "invalid_map_url"
        if "unsafe shutdown file" in low or "failed to get a lock on the unsafeshutdown" in low:
            return "unsafe_shutdown_lock"
        if "cannot find the file specified" in low or "winerror 2" in low:
            return "missing_executable"
        return ""
