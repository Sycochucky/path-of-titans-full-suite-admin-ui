from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from core.config_model import ServerConfig


RUNTIME_STATES = {
    "IDLE",
    "PRECHECK",
    "SELF_HEAL",
    "UPDATING",
    "STARTING",
    "READY",
    "DEGRADED",
    "STOPPING",
    "FAILED",
}


@dataclass
class RuntimeEvent:
    at: str
    state: str
    detail: str = ""


@dataclass
class RuntimeAction:
    action: str
    delay_ms: int = 0
    reason: str = ""


@dataclass
class RuntimeStatus:
    state: str
    retry_count: int
    retry_cap: int
    pending_start_after_update: bool
    auth_locked: bool
    mode_lock_reason: str
    last_error: str
    timeline: list[RuntimeEvent] = field(default_factory=list)


class RuntimeController:
    def __init__(self, max_retries: int = 2, base_backoff_ms: int = 1500) -> None:
        self.max_retries = max(0, int(max_retries))
        self.base_backoff_ms = max(200, int(base_backoff_ms))
        self.state = "IDLE"
        self.retry_count = 0
        self.pending_start_after_update = False
        self.auth_locked = False
        self.mode_lock_reason = ""
        self.last_error = ""
        self.map_recovery_attempted = False
        self._intentional_stop_pending = False
        self._timeline: list[RuntimeEvent] = []
        self._record("IDLE", "controller initialized")

    def _now(self) -> str:
        return datetime.now().isoformat(timespec="seconds")

    def _record(self, state: str, detail: str = "") -> None:
        self.state = state if state in RUNTIME_STATES else "FAILED"
        self._timeline.append(
            RuntimeEvent(at=self._now(), state=self.state, detail=detail)
        )
        if len(self._timeline) > 300:
            self._timeline = self._timeline[-300:]

    def transition(self, state: str, detail: str = "") -> None:
        self._record(state, detail)

    def get_status(self) -> RuntimeStatus:
        return RuntimeStatus(
            state=self.state,
            retry_count=self.retry_count,
            retry_cap=self.max_retries,
            pending_start_after_update=self.pending_start_after_update,
            auth_locked=self.auth_locked,
            mode_lock_reason=self.mode_lock_reason,
            last_error=self.last_error,
            timeline=list(self._timeline),
        )

    def render_timeline(self) -> str:
        lines = ["Startup Timeline", "================"]
        for item in self._timeline:
            detail = f" - {item.detail}" if item.detail else ""
            lines.append(f"{item.at} [{item.state}]{detail}")
        return "\n".join(lines) + "\n"

    def reset_retries(self) -> None:
        self.retry_count = 0

    def unlock_auth(self) -> None:
        self.auth_locked = False

    def set_mode_lock(self, reason: str) -> None:
        self.mode_lock_reason = reason

    def clear_mode_lock(self) -> None:
        self.mode_lock_reason = ""

    def request_start_after_update(self) -> None:
        self.pending_start_after_update = True

    def cancel_start_after_update(self) -> None:
        self.pending_start_after_update = False

    def _can_retry(self) -> bool:
        return (not self.auth_locked) and self.retry_count < self.max_retries

    def _next_backoff(self) -> int:
        return self.base_backoff_ms * (2**self.retry_count)

    def validate_mode_lock(
        self,
        runtime_mode: str,
        service_running: bool,
        manual_running: bool,
        action: str,
    ) -> tuple[bool, str]:
        mode = (runtime_mode or "Hybrid Safe").strip()
        manual_actions = {
            "start",
            "restart",
            "update",
            "auto_heal_and_start",
            "pipeline",
        }
        service_actions = {"service_start", "service_restart", "service_install"}
        if action in manual_actions:
            if mode == "Service Only":
                reason = "Runtime mode is Service Only. Manual process launch blocked."
                self.set_mode_lock(reason)
                return False, reason
            if service_running:
                reason = (
                    "Service is running. Stop service first to use manual process mode."
                )
                self.set_mode_lock(reason)
                return False, reason
        if action in service_actions:
            if mode == "Manual Only":
                reason = "Runtime mode is Manual Only. Service operations blocked."
                self.set_mode_lock(reason)
                return False, reason
            if manual_running:
                reason = (
                    "Manual server process is running. Stop it before service actions."
                )
                self.set_mode_lock(reason)
                return False, reason
        if mode == "Hybrid Safe" and service_running and manual_running:
            reason = (
                "Manual process and service are both running. Resolve conflict first."
            )
            self.set_mode_lock(reason)
            return False, reason
        self.clear_mode_lock()
        return True, ""

    def start(self, cfg: ServerConfig) -> RuntimeAction:
        self.transition("PRECHECK", f"start requested for {cfg.install_dir}")
        return RuntimeAction(action="start")

    def stop(self, cfg: ServerConfig, force: bool = False) -> RuntimeAction:
        detail = "force stop requested" if force else "stop requested"
        self._intentional_stop_pending = True
        self.transition("STOPPING", detail)
        return RuntimeAction(action="stop")

    def restart(self, cfg: ServerConfig) -> RuntimeAction:
        self._intentional_stop_pending = True
        self.transition("STOPPING", "restart requested")
        return RuntimeAction(action="restart", delay_ms=1200)

    def mark_intentional_stop(self, detail: str = "intentional stop requested") -> None:
        self._intentional_stop_pending = True
        self.transition("STOPPING", detail)

    def update(self, cfg: ServerConfig) -> RuntimeAction:
        self.transition("UPDATING", f"update requested for {cfg.beta_branch}")
        return RuntimeAction(action="update")

    def auto_heal_and_start(self, cfg: ServerConfig) -> RuntimeAction:
        self.reset_retries()
        self.auth_locked = False
        self.pending_start_after_update = True
        self.transition("SELF_HEAL", f"auto-heal requested for {cfg.install_dir}")
        return RuntimeAction(action="update")

    def register_log_line(self, line: str) -> list[RuntimeAction]:
        low = line.lower()
        actions: list[RuntimeAction] = []
        if "authresult != success" in low:
            self.auth_locked = True
            self.pending_start_after_update = False
            self.last_error = "Authentication failed (AuthResult != Success)."
            self.transition("FAILED", self.last_error)
            return actions
        if "match state changed from waitingtostart to inprogress" in low:
            self.transition("READY", "runtime signaled ready state")
            self.last_error = ""
        return actions

    def on_process_exit(self, kind: str, code: int) -> list[RuntimeAction]:
        actions: list[RuntimeAction] = []
        if self._intentional_stop_pending:
            self._intentional_stop_pending = False
            if kind == "update":
                self.pending_start_after_update = False
            self.transition("IDLE", "intentional stop completed")
            return actions
        if kind == "update":
            if code == 0:
                if self.pending_start_after_update and not self.auth_locked:
                    self.pending_start_after_update = False
                    self.transition("STARTING", "update completed; scheduling start")
                    actions.append(
                        RuntimeAction(
                            action="start", delay_ms=400, reason="post-update start"
                        )
                    )
                else:
                    self.transition("IDLE", "update completed")
                return actions
            self.last_error = f"Updater exited with code {code}."
            if self.pending_start_after_update and self._can_retry():
                delay = self._next_backoff()
                self.retry_count += 1
                self.transition(
                    "DEGRADED", f"{self.last_error} retrying update in {delay}ms"
                )
                actions.append(
                    RuntimeAction(
                        action="update", delay_ms=delay, reason="retry update"
                    )
                )
            else:
                self.pending_start_after_update = False
                self.transition("FAILED", self.last_error)
            return actions
        if kind == "server":
            if code == 0:
                self.transition("IDLE", "server exited cleanly")
                self.retry_count = 0
                return actions
            self.last_error = f"Server exited with code {code}."
            self.transition("FAILED", self.last_error)
            return actions
        self.transition("IDLE", f"{kind} exited ({code})")
        return actions
