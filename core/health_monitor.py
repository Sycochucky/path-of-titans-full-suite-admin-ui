from __future__ import annotations

import csv
import io
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Callable

try:
    import psutil  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    psutil = None


@dataclass
class HealthSnapshot:
    pid: int | None
    uptime_s: int
    cpu_pct: float
    ram_mb: float
    state: str
    restart_count: int
    last_error: str


class HealthMonitor:
    def __init__(
        self,
        snapshot_cb: Callable[[HealthSnapshot], None],
        get_pid: Callable[[], int | None],
        get_state: Callable[[], str],
        get_restart_count: Callable[[], int],
        get_last_error: Callable[[], str],
        interval_sec: float = 5.0,
    ) -> None:
        self._snapshot_cb = snapshot_cb
        self._get_pid = get_pid
        self._get_state = get_state
        self._get_restart_count = get_restart_count
        self._get_last_error = get_last_error
        self._interval_sec = max(1.0, float(interval_sec))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._pid_started_at: dict[int, float] = {}
        self._ps_process: dict[int, "psutil.Process"] = {}

    def set_interval(self, interval_sec: float) -> None:
        self._interval_sec = max(1.0, float(interval_sec))

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _run(self) -> None:
        while not self._stop.is_set():
            snapshot = self._collect()
            self._snapshot_cb(snapshot)
            self._stop.wait(self._interval_sec)

    def _collect(self) -> HealthSnapshot:
        pid = self._get_pid()
        state = self._get_state()
        restart_count = self._get_restart_count()
        last_error = self._get_last_error()
        uptime_s = 0
        cpu_pct = 0.0
        ram_mb = 0.0
        if pid:
            uptime_s, cpu_pct, ram_mb = self._process_metrics(pid)
        return HealthSnapshot(
            pid=pid,
            uptime_s=uptime_s,
            cpu_pct=cpu_pct,
            ram_mb=ram_mb,
            state=state,
            restart_count=restart_count,
            last_error=last_error,
        )

    def _process_metrics(self, pid: int) -> tuple[int, float, float]:
        if psutil is not None:
            try:
                proc = self._ps_process.get(pid)
                if proc is None:
                    proc = psutil.Process(pid)
                    proc.cpu_percent(interval=None)
                    self._ps_process[pid] = proc
                cpu = float(proc.cpu_percent(interval=None))
                ram = float(proc.memory_info().rss) / (1024 * 1024)
                uptime = int(max(0.0, time.time() - float(proc.create_time())))
                return uptime, cpu, ram
            except Exception:
                pass
        return self._process_metrics_fallback(pid)

    def _process_metrics_fallback(self, pid: int) -> tuple[int, float, float]:
        started = self._pid_started_at.setdefault(pid, time.time())
        uptime = int(max(0.0, time.time() - started))
        try:
            out = subprocess.check_output(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                text=True,
                encoding="utf-8",
                errors="replace",
            ).strip()
            if not out or out.startswith("INFO:"):
                return 0, 0.0, 0.0
            rows = list(csv.reader(io.StringIO(out)))
            if not rows:
                return 0, 0.0, 0.0
            mem_field = rows[0][-1]
            digits = "".join(ch for ch in mem_field if ch.isdigit())
            ram = (float(digits) / 1024.0) if digits else 0.0
            return uptime, 0.0, ram
        except Exception:
            return uptime, 0.0, 0.0
