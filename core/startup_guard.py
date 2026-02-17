from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def stable_payload_signature(payload: dict[str, str]) -> str:
    text = json.dumps(payload, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class StartupAttemptState:
    attempt_id: int
    started_at: str
    ready_seen: bool = False
    unsafe_lock_seen: bool = False
    map_invalid_seen: bool = False
    last_ready_at: str = ""
    recovery_actions: set[str] = field(default_factory=set)

    def signals(self) -> list[str]:
        out: list[str] = []
        if self.unsafe_lock_seen:
            out.append("unsafe_lock")
        if self.map_invalid_seen:
            out.append("map_invalid")
        return out


@dataclass
class AutoHealRunContext:
    heal_run_id: int = 0
    heal_active: bool = False
    write_done: bool = False
    backup_done: bool = False
    last_write_signature: str = ""
    unsafe_recovery_count: int = 0
    map_recovery_count: int = 0
    pending_recovery_reason: str = ""
    started_at: str = ""


class StartupGuard:
    def __init__(self) -> None:
        self._attempt_seq = 0
        self.current_attempt: StartupAttemptState | None = None
        self.heal = AutoHealRunContext()
        self.last_attempt_summary = ""

    def begin_attempt(self) -> StartupAttemptState:
        self._attempt_seq += 1
        self.current_attempt = StartupAttemptState(
            attempt_id=self._attempt_seq,
            started_at=_now_iso(),
        )
        return self.current_attempt

    def begin_heal_run(self) -> AutoHealRunContext:
        self.heal = AutoHealRunContext(
            heal_run_id=self.heal.heal_run_id + 1,
            heal_active=True,
            started_at=_now_iso(),
        )
        return self.heal

    def end_heal_run(self) -> None:
        self.heal.heal_active = False
        self.heal.pending_recovery_reason = ""

    def classify_line(self, line: str) -> tuple[str, bool]:
        low = line.lower()
        issue = ""
        if "unsafe shutdown file" in low or "failed to get a lock on the unsafeshutdown" in low:
            issue = "unsafe_shutdown_lock"
        elif "travel url invalid" in low:
            issue = "invalid_map_url"
        # Treat READY only when gameplay state actually reaches InProgress.
        ready = "match state changed from waitingtostart to inprogress" in low
        return issue, ready

    def observe_line(self, line: str) -> tuple[str, bool, bool, bool]:
        issue, ready = self.classify_line(line)
        if self.current_attempt is None:
            return issue, ready, False, False
        new_issue = False
        new_ready = False
        if issue == "unsafe_shutdown_lock":
            new_issue = not self.current_attempt.unsafe_lock_seen
            self.current_attempt.unsafe_lock_seen = True
        elif issue == "invalid_map_url":
            new_issue = not self.current_attempt.map_invalid_seen
            self.current_attempt.map_invalid_seen = True
        if ready and not self.current_attempt.ready_seen:
            self.current_attempt.ready_seen = True
            self.current_attempt.last_ready_at = _now_iso()
            new_ready = True
        return issue, ready, new_issue, new_ready

    def recovery_chip_state(self) -> str:
        if self.heal.pending_recovery_reason:
            return "Recovering"
        att = self.current_attempt
        if att is None:
            return "Idle"
        has_signal = att.unsafe_lock_seen or att.map_invalid_seen
        if has_signal and not att.ready_seen:
            return "Pending Signal"
        if has_signal and att.ready_seen:
            return "Crash-Gated Suppressed"
        return "Idle"

    def choose_crash_gated_recovery(self, unsafe_policy: str, map_policy: str) -> str:
        att = self.current_attempt
        if att is None or att.ready_seen:
            return ""
        if att.unsafe_lock_seen and unsafe_policy == "crash_gated":
            if self.heal.unsafe_recovery_count < 1 and "unsafe_shutdown_lock" not in att.recovery_actions:
                att.recovery_actions.add("unsafe_shutdown_lock")
                self.heal.unsafe_recovery_count += 1
                self.heal.pending_recovery_reason = "unsafe_shutdown_lock"
                return "unsafe_shutdown_lock"
        if att.map_invalid_seen and map_policy == "crash_gated":
            if self.heal.map_recovery_count < 1 and "invalid_map_url" not in att.recovery_actions:
                att.recovery_actions.add("invalid_map_url")
                self.heal.map_recovery_count += 1
                self.heal.pending_recovery_reason = "invalid_map_url"
                return "invalid_map_url"
        return ""

    def clear_pending_recovery(self) -> None:
        self.heal.pending_recovery_reason = ""

    def mark_write(self, signature: str, wrote: bool, backup_performed: bool) -> None:
        if not self.heal.heal_active:
            return
        if wrote:
            self.heal.write_done = True
            self.heal.last_write_signature = signature
        if backup_performed:
            self.heal.backup_done = True

    def should_write(self, signature: str, policy: str) -> tuple[bool, bool, str]:
        if not self.heal.heal_active:
            return True, True, "manual_write"
        changed = signature != self.heal.last_write_signature
        mode = (policy or "write_once_backup_once").strip()
        if mode == "write_backup_each":
            return True, True, "policy write_backup_each"
        if mode == "write_each_backup_once":
            return True, (not self.heal.backup_done), "policy write_each_backup_once"
        # Default: write_once_backup_once
        if not self.heal.write_done:
            return True, (not self.heal.backup_done), "first auto-heal write"
        if changed:
            return True, False, "config changed during auto-heal"
        return False, False, "using existing written config for retry"

    def summarize_attempt(self, exit_code: int, action: str) -> str:
        att = self.current_attempt
        if att is None:
            text = f"[startup] no active attempt exit={exit_code} action={action}"
            self.last_attempt_summary = text
            return text
        signals = ",".join(att.signals()) if att.signals() else "none"
        ready = "yes" if att.ready_seen else "no"
        text = (
            f"[startup] attempt={att.attempt_id} ready={ready} "
            f"signals={signals} exit={exit_code} action={action}"
        )
        self.last_attempt_summary = text
        return text
