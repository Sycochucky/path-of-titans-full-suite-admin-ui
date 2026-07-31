from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from pathlib import PurePosixPath
import os
import glob
import tempfile
import urllib.request
import zipfile
import ctypes

from core.config_model import ServerConfig


SUBPROCESS_TIMEOUT_SEC = 15


@dataclass
class ServiceStatus:
    raw: str
    state: str
    running: bool
    startup_type: str = ""


class ServiceManager:
    def __init__(self, nssm_path: str = "") -> None:
        self.nssm_path = nssm_path.strip()

    def discover_nssm(self) -> str:
        for candidate in self._candidate_paths():
            resolved = self._resolve_candidate(candidate)
            if resolved:
                self.nssm_path = resolved
                return resolved
        found = shutil.which("nssm")
        if found:
            resolved = self._resolve_candidate(found)
            if resolved:
                self.nssm_path = resolved
                return resolved
        # "where" can find executables that are not exposed through shutil.which in some shells.
        try:
            res = subprocess.run(
                ["where", "nssm"],
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                check=False,
                timeout=SUBPROCESS_TIMEOUT_SEC,
            )
            if res.returncode != 0:
                return ""
            for line in res.stdout.splitlines():
                resolved = self._resolve_candidate(line.strip())
                if resolved:
                    self.nssm_path = resolved
                    return resolved
        except Exception:
            pass
        return ""

    def ensure_nssm(self, install_dir: str) -> str:
        found = self.discover_nssm()
        if found:
            return found
        target_root = Path(install_dir) / "tools" / "nssm"
        installed = self._install_local_nssm(target_root)
        if installed:
            self.nssm_path = installed
            return installed
        return ""

    def _candidate_paths(self) -> list[str]:
        candidates: list[str] = []
        if self.nssm_path:
            candidates.append(self.nssm_path)
        program_data = os.environ.get("ProgramData", r"C:\ProgramData")
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        user_profile = os.environ.get("USERPROFILE", "")
        candidates.extend(
            [
                r"C:\nssm\nssm.exe",
                r"C:\nssm\win64\nssm.exe",
                r"C:\nssm\win32\nssm.exe",
                r"C:\Program Files\nssm\nssm.exe",
                r"C:\Program Files\nssm\win64\nssm.exe",
                r"C:\Program Files (x86)\nssm\nssm.exe",
                r"C:\Program Files (x86)\nssm\win32\nssm.exe",
                rf"{program_data}\chocolatey\bin\nssm.exe",
                rf"{program_data}\chocolatey\lib\nssm\tools\nssm-2.24\win64\nssm.exe",
                rf"{program_data}\chocolatey\lib\nssm\tools\nssm-2.24\win32\nssm.exe",
                rf"{user_profile}\scoop\apps\nssm\current\win64\nssm.exe",
                rf"{user_profile}\scoop\apps\nssm\current\win32\nssm.exe",
                rf"{local_app_data}\Microsoft\WinGet\Packages\NSSM.NSSM*\nssm-2.24\win64\nssm.exe",
                rf"{local_app_data}\Microsoft\WinGet\Packages\NSSM.NSSM*\nssm-2.24\win32\nssm.exe",
            ]
        )
        return candidates

    def _resolve_candidate(self, candidate: str) -> str:
        raw = str(candidate or "").strip().strip('"')
        if not raw:
            return ""
        if "*" in raw:
            for item in sorted(glob.glob(raw)):
                match = Path(item)
                if match.exists() and match.is_file():
                    return str(match)
            return ""
        path = Path(raw)
        if path.is_file():
            return str(path)
        if path.is_dir():
            for rel in ("nssm.exe", r"win64\nssm.exe", r"win32\nssm.exe"):
                probe = path / rel
                if probe.exists() and probe.is_file():
                    return str(probe)
        common = [
            "nssm.exe",
            "win64/nssm.exe",
            "win32/nssm.exe",
        ]
        for rel in common:
            probe = Path.cwd() / rel
            if probe.exists() and probe.is_file():
                return str(probe)
        return ""

    def _install_local_nssm(self, target_root: Path) -> str:
        target_root.mkdir(parents=True, exist_ok=True)
        zip_urls = [
            "https://nssm.cc/release/nssm-2.24.zip",
            "https://nssm.cc/ci/nssm-2.24-101-g897c7ad.zip",
        ]
        for zip_url in zip_urls:
            try:
                with tempfile.TemporaryDirectory(prefix="pot_nssm_") as temp_dir:
                    temp_path = Path(temp_dir)
                    zip_path = temp_path / "nssm.zip"
                    urllib.request.urlretrieve(zip_url, zip_path)
                    with zipfile.ZipFile(zip_path, "r") as zf:
                        self._safe_extract_zip(zf, temp_path / "extract")
                    extracted = temp_path / "extract"
                    candidates = list(extracted.rglob("nssm.exe"))
                    if not candidates:
                        continue
                    preferred = None
                    for item in candidates:
                        low = str(item).lower()
                        if "\\win64\\" in low or "/win64/" in low:
                            preferred = item
                            break
                    src = preferred or candidates[0]
                    dest = target_root / "win64" / "nssm.exe"
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dest)
                    return str(dest)
            except Exception:
                continue
        return ""

    def _exe(self) -> str:
        path = self.discover_nssm()
        if not path:
            raise FileNotFoundError("nssm.exe not found")
        return path

    def _safe_extract_zip(self, zf: zipfile.ZipFile, destination: Path) -> None:
        dest_root = destination.resolve()
        for info in zf.infolist():
            name = str(info.filename or "")
            parts = PurePosixPath(name).parts
            if not name or name.startswith("/") or ".." in parts:
                raise ValueError(f"Unsafe archive member path: {name}")
            target = (destination / name).resolve()
            if target != dest_root and not str(target).startswith(
                str(dest_root) + os.sep
            ):
                raise ValueError(f"Archive path escapes destination: {name}")
        zf.extractall(destination)

    def _decode_nssm_output(self, raw: bytes) -> str:
        if not raw:
            return ""
        for enc in ("utf-8", "utf-16-le", "utf-16"):
            try:
                text = raw.decode(enc)
                # NSSM sometimes returns UTF-16 with embedded NULs.
                cleaned = text.replace("\x00", "").strip()
                if cleaned:
                    return cleaned
            except Exception:
                continue
        return raw.decode("latin-1", errors="replace").replace("\x00", "").strip()

    def _run_nssm(self, args: list[str], check: bool = True) -> str:
        cmd = [self._exe(), *args]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            check=False,
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )
        out = self._decode_nssm_output((proc.stdout or b"") + (proc.stderr or b""))
        if check and proc.returncode != 0:
            low = out.lower()
            if "access is denied" in low:
                raise PermissionError(
                    "NSSM access denied. Run the app as Administrator."
                )
            if "does not exist as an installed service" in low:
                raise FileNotFoundError("Service is not installed.")
            raise subprocess.CalledProcessError(proc.returncode, cmd, output=out)
        return out

    def is_elevated(self) -> bool:
        if os.name != "nt":
            return True
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False

    def install_service(self, cfg: ServerConfig) -> str:
        start_bat = str(Path(cfg.install_dir) / "Start.bat")
        quoted_start_bat = f'"{start_bat}"'
        log_dir = Path(cfg.service_log_dir.strip() or (Path(cfg.install_dir) / "logs"))
        log_dir.mkdir(parents=True, exist_ok=True)
        cmds = [
            ["install", cfg.service_name, "cmd.exe", "/c", quoted_start_bat],
            ["set", cfg.service_name, "AppDirectory", cfg.install_dir],
            [
                "set",
                cfg.service_name,
                "Start",
                "SERVICE_AUTO_START"
                if cfg.service_autostart
                else "SERVICE_DEMAND_START",
            ],
            ["set", cfg.service_name, "AppRestartDelay", "5000"],
            ["set", cfg.service_name, "AppStdout", str(log_dir / "service_stdout.log")],
            ["set", cfg.service_name, "AppStderr", str(log_dir / "service_stderr.log")],
        ]
        logs = []
        for cmd in cmds:
            logs.append(self._run_nssm(cmd))
        return "\n".join(logs)

    def start_service(self, name: str) -> str:
        return self._run_nssm(["start", name])

    def stop_service(self, name: str) -> str:
        return self._run_nssm(["stop", name])

    def restart_service(self, name: str) -> str:
        out1 = self.stop_service(name)
        out2 = self.start_service(name)
        return "\n".join([out1, out2]).strip()

    def remove_service(self, name: str) -> str:
        return self._run_nssm(["remove", name, "confirm"])

    def status_service(self, name: str) -> str:
        return self._run_nssm(["status", name])

    def status_details(self, name: str) -> ServiceStatus:
        raw = self.status_service(name)
        raw_clean = raw.replace("\x00", "")
        low = raw_clean.lower()
        state = "UNKNOWN"
        running = False
        if "service_running" in low or "running" in low:
            state = "RUNNING"
            running = True
        elif "service_stopped" in low or "stopped" in low:
            state = "STOPPED"
        startup = ""
        try:
            sc = subprocess.check_output(
                ["sc", "qc", name],
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=SUBPROCESS_TIMEOUT_SEC,
            )
            for line in sc.splitlines():
                if "START_TYPE" in line:
                    startup = line.split(":", 1)[-1].strip()
                    break
        except Exception:
            startup = ""
        return ServiceStatus(
            raw=raw, state=state, running=running, startup_type=startup
        )

    def can_control_service(
        self, cfg: ServerConfig, manual_running: bool, action: str
    ) -> tuple[bool, str]:
        mode = (cfg.runtime_mode or "Hybrid Safe").strip()
        if mode == "Manual Only":
            return False, "Runtime mode is Manual Only."
        if action in {"start", "restart", "install"} and manual_running:
            return (
                False,
                "Manual server process is running. Stop it before service actions.",
            )
        return True, ""
