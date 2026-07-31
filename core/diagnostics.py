from __future__ import annotations

import re
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

from core.config_model import ServerConfig
from core.file_writer import start_bat_needs_map_fix
from core.security import is_probably_truncated_token, resolve_auth_token


SUBPROCESS_TIMEOUT_SEC = 12


@dataclass
class DiagnosticResult:
    name: str
    ok: bool
    detail: str
    severity: str = "info"
    remediation: str = ""


def run_diagnostics(cfg: ServerConfig) -> list[DiagnosticResult]:
    install = Path(cfg.install_dir)
    out: list[DiagnosticResult] = []
    out.append(
        DiagnosticResult(
            "Install directory",
            install.exists(),
            str(install),
            severity="error" if not install.exists() else "info",
            remediation="Create or select a valid install directory.",
        )
    )
    updater = install / "AlderonGamesCmd-Win64.exe"
    server_exe = (
        install
        / "PathOfTitans"
        / "Binaries"
        / "Win64"
        / "PathOfTitansServer-Win64-Shipping.exe"
    )
    out.append(
        DiagnosticResult(
            "Updater executable",
            updater.exists(),
            str(updater),
            severity="warn" if not updater.exists() else "info",
            remediation="Run update/repair to download AlderonGamesCmd-Win64.exe.",
        )
    )
    out.append(
        DiagnosticResult(
            "Server executable",
            server_exe.exists(),
            str(server_exe),
            severity="warn" if not server_exe.exists() else "info",
            remediation="Run updater to install dedicated server binaries.",
        )
    )
    token = resolve_auth_token(cfg.auth_token)
    token_truncated = is_probably_truncated_token(token)
    token_ok = bool(token) and not token_truncated
    token_detail = "AG_AUTH_TOKEN or UI"
    token_remediation = "Set AG_AUTH_TOKEN or paste a valid hosting token in UI."
    if token_truncated:
        token_detail = "AG_AUTH_TOKEN length is 1023 (likely truncated)"
        token_remediation = "Re-save AG_AUTH_TOKEN via the app Save Token action (avoid setx for long tokens)."
    out.append(
        DiagnosticResult(
            "Auth token",
            token_ok,
            token_detail,
            severity="error" if not token_ok else "info",
            remediation=token_remediation,
        )
    )
    try:
        uuid.UUID(cfg.server_guid)
        guid_ok = True
    except Exception:
        guid_ok = False
    out.append(
        DiagnosticResult(
            "Server GUID",
            guid_ok,
            cfg.server_guid or "(empty)",
            severity="error" if not guid_ok else "info",
            remediation="Generate a new UUIDv4 GUID from the UI.",
        )
    )
    out.append(
        DiagnosticResult(
            "Port range",
            1 <= cfg.port <= 65535,
            str(cfg.port),
            severity="error" if not (1 <= cfg.port <= 65535) else "info",
            remediation="Set a server port between 1 and 65535.",
        )
    )
    out.append(
        DiagnosticResult(
            "RCON port range",
            1 <= cfg.rcon_port <= 65535,
            str(cfg.rcon_port),
            severity="error" if not (1 <= cfg.rcon_port <= 65535) else "info",
            remediation="Set an RCON port between 1 and 65535.",
        )
    )
    rcon_pwd_ok = bool(str(cfg.rcon_password or "").strip())
    out.append(
        DiagnosticResult(
            "RCON password",
            rcon_pwd_ok,
            "configured" if rcon_pwd_ok else "missing",
            severity="warn" if not rcon_pwd_ok else "info",
            remediation="Set RCON password for Source RCON command management.",
        )
    )
    out.append(
        DiagnosticResult(
            "Restart time format",
            bool(re.match(r"^\d{2}:\d{2}$", cfg.restart_time)),
            cfg.restart_time,
            severity="warn"
            if not bool(re.match(r"^\d{2}:\d{2}$", cfg.restart_time))
            else "info",
            remediation="Use HH:MM format for scheduled tasks.",
        )
    )
    lock = install / "PathOfTitans" / "Saved" / "UnsafeShutdown.tmp"
    out.append(
        DiagnosticResult(
            "Unsafe shutdown lock",
            not lock.exists(),
            str(lock),
            severity="warn" if lock.exists() else "info",
            remediation="Use auto-heal to remove stale lock files before startup.",
        )
    )
    start_bat = install / "Start.bat"
    start_bat_ok = start_bat.exists() and (not start_bat_needs_map_fix(start_bat))
    detail = "map-first launch args OK"
    if not start_bat.exists():
        detail = "missing"
    elif not start_bat_ok:
        detail = "legacy port-first launch args detected"
    out.append(
        DiagnosticResult(
            "Start script launch args",
            start_bat_ok,
            detail,
            severity="warn" if not start_bat_ok else "info",
            remediation="Use Write Files (or Auto Heal & Start) to regenerate Start.bat with map-first launch args.",
        )
    )
    out.append(_check_service(cfg.service_name))
    out.append(_check_firewall_port(cfg.port))
    out.append(_check_firewall_port(cfg.rcon_port))
    if str(cfg.database).strip().lower() == "remote":
        cache_host = str(getattr(cfg, "database_cache_host", "") or "").strip()
        cache_pwd = str(getattr(cfg, "database_cache_password", "") or "").strip()
        cache_port = int(getattr(cfg, "database_cache_port", 6379) or 6379)
        out.append(
            DiagnosticResult(
                "DatabaseCache host",
                bool(cache_host),
                cache_host or "missing",
                severity="warn" if not cache_host else "info",
                remediation="Configure database cache host for remote mode.",
            )
        )
        out.append(
            DiagnosticResult(
                "DatabaseCache password",
                bool(cache_pwd),
                "configured" if cache_pwd else "missing",
                severity="warn" if not cache_pwd else "info",
                remediation="Configure database cache password for remote mode.",
            )
        )
        out.append(
            DiagnosticResult(
                "DatabaseCache port",
                1 <= cache_port <= 65535,
                str(cache_port),
                severity="warn" if not (1 <= cache_port <= 65535) else "info",
                remediation="Set database cache port between 1 and 65535.",
            )
        )
    return out


def check_port_usage(port: int, rcon_port: int) -> list[str]:
    out = subprocess.check_output(
        ["netstat", "-ano"],
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=SUBPROCESS_TIMEOUT_SEC,
    )
    p1 = f":{port}"
    p2 = f":{rcon_port}"
    return [ln for ln in out.splitlines() if p1 in ln or p2 in ln]


def _check_service(name: str) -> DiagnosticResult:
    if not name.strip():
        return DiagnosticResult(
            "Service state",
            False,
            "(service name missing)",
            severity="warn",
            remediation="Set a service name if using NSSM service mode.",
        )
    try:
        out = subprocess.check_output(
            ["sc", "query", name],
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )
        low = out.lower()
        if "running" in low:
            return DiagnosticResult("Service state", True, "RUNNING", severity="info")
        if "stopped" in low:
            return DiagnosticResult(
                "Service state",
                True,
                "STOPPED",
                severity="info",
                remediation="Service is installed and stopped.",
            )
        return DiagnosticResult(
            "Service state",
            True,
            out.strip().splitlines()[0] if out.strip() else "UNKNOWN",
            severity="info",
        )
    except Exception:
        return DiagnosticResult(
            "Service state",
            False,
            f"Not found: {name}",
            severity="warn",
            remediation="Install service via NSSM if you need service mode.",
        )


def _check_firewall_port(port: int) -> DiagnosticResult:
    try:
        out = subprocess.check_output(
            ["netsh", "advfirewall", "firewall", "show", "rule", "name=all"],
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )
        ok = f"LocalPort: {port}" in out or f"localport={port}" in out.lower()
        return DiagnosticResult(
            f"Firewall rule for {port}",
            ok,
            "present" if ok else "missing",
            severity="warn" if not ok else "info",
            remediation=f"Use Install Firewall Rules to open port {port}.",
        )
    except Exception:
        return DiagnosticResult(
            f"Firewall rule for {port}",
            False,
            "unable to query firewall",
            severity="warn",
            remediation="Run as administrator and query/install firewall rules.",
        )
