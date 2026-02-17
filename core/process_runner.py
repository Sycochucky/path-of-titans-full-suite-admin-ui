from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

from core.security import redact_sensitive


def normalize_command_executable(cmd: list[str], cwd: Path) -> list[str]:
    if not cmd:
        return cmd
    out = list(cmd)
    exe_raw = str(out[0]).strip().strip('"')
    if not exe_raw:
        return out
    exe = Path(exe_raw)
    if exe.is_absolute():
        if exe.exists():
            out[0] = str(exe)
            return out
        alt = cwd / exe.name
        if alt.exists():
            out[0] = str(alt)
            return out
        return out
    candidate = cwd / exe_raw
    if candidate.exists():
        out[0] = str(candidate)
        return out
    if os.name == "nt" and not exe_raw.lower().endswith(".exe"):
        with_ext = cwd / f"{exe_raw}.exe"
        if with_ext.exists():
            out[0] = str(with_ext)
            return out
    resolved = shutil.which(exe_raw)
    if resolved:
        out[0] = resolved
    return out


class ProcessRunner:
    def __init__(
        self,
        log_cb: Callable[[str, str], None],
        status_cb: Callable[[str], None],
        exit_cb: Callable[[str, int], None] | None = None,
    ) -> None:
        self._proc: subprocess.Popen | None = None
        self._kind: str = ""
        self._proc_start_ts: float = 0.0
        self._log_cb = log_cb
        self._status_cb = status_cb
        self._exit_cb = exit_cb
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        with self._lock:
            proc = self._proc
        if proc is None:
            return False
        return proc.poll() is None

    @property
    def kind(self) -> str:
        with self._lock:
            return self._kind

    @property
    def pid(self) -> int | None:
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                return None
            return self._proc.pid

    @property
    def uptime_s(self) -> int:
        with self._lock:
            proc = self._proc
            started = self._proc_start_ts
        if proc is None or proc.poll() is not None or started <= 0:
            return 0
        return max(0, int(time.time() - started))

    def start(self, cmd: list[str], cwd: Path, kind: str, env: dict[str, str] | None = None) -> None:
        with self._lock:
            if self._proc and self._proc.poll() is None:
                raise RuntimeError("A process is already running.")
            self._proc = None
            self._kind = ""
            self._proc_start_ts = 0.0
        if not cwd.exists():
            raise FileNotFoundError(str(cwd))
        cmd = normalize_command_executable(cmd, cwd)
        self._log_cb("cmd", redact_sensitive("$ " + " ".join(cmd)))
        merged_env = os.environ.copy()
        if env:
            merged_env.update({k: str(v) for k, v in env.items()})
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=merged_env,
            )
        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"{exc}. Command executable not found: {cmd[0]} (cwd={cwd})"
            ) from exc
        with self._lock:
            self._proc = proc
            self._kind = kind
            self._proc_start_ts = time.time()
        self._status_cb(kind)
        threading.Thread(target=self._consume, daemon=True).start()

    def stop(self, force: bool = False, timeout_s: float = 8.0) -> None:
        with self._lock:
            proc = self._proc
        if not proc or proc.poll() is not None:
            return
        if force:
            proc.kill()
            self._log_cb("warn", "Sent force kill signal.")
            return
        proc.terminate()
        self._log_cb("warn", "Sent terminate signal.")
        try:
            proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            proc.kill()
            self._log_cb("warn", "Process did not stop in time; forced kill.")

    def _consume(self) -> None:
        with self._lock:
            proc = self._proc
            kind = self._kind
        if proc is None or proc.stdout is None:
            return
        for line in proc.stdout:
            self._log_cb("info", line.rstrip("\n"))
        code = proc.wait()
        self._log_cb("info", f"[{kind}] process exited with code {code}")
        with self._lock:
            if self._proc is proc:
                self._proc = None
                self._kind = ""
                self._proc_start_ts = 0.0
        self._status_cb("")
        if self._exit_cb is not None:
            self._exit_cb(kind, code)
