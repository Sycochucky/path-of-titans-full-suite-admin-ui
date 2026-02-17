from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path


MCRCON_CANDIDATE_URLS = [
    "https://github.com/Tiiffi/mcrcon/releases/latest/download/mcrcon-v0.7.2-win64.zip",
    "https://github.com/Tiiffi/mcrcon/releases/latest/download/mcrcon-win64.zip",
    "https://github.com/Tiiffi/mcrcon/releases/latest/download/mcrcon.exe",
]


def _resolve_existing(configured_path: str, install_dir: str) -> Path | None:
    if configured_path.strip():
        candidate = Path(configured_path.strip()).expanduser()
        if candidate.exists():
            return candidate
    install = Path(install_dir).expanduser()
    local_tool = install / "tools" / "mcrcon.exe"
    if local_tool.exists():
        return local_tool
    path_hit = shutil.which("mcrcon")
    if path_hit:
        return Path(path_hit)
    if os.name == "nt":
        try:
            probe = subprocess.run(
                ["where", "mcrcon"],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if probe.returncode == 0:
                for raw in probe.stdout.splitlines():
                    candidate = Path(raw.strip())
                    if candidate.exists():
                        return candidate
        except Exception:
            pass
    return None


def ensure_mcrcon(install_dir: str, configured_path: str = "") -> Path:
    existing = _resolve_existing(configured_path, install_dir)
    if existing is not None:
        return existing

    install = Path(install_dir).expanduser()
    tools_dir = install / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    destination = tools_dir / "mcrcon.exe"

    last_error: Exception | None = None
    for url in MCRCON_CANDIDATE_URLS:
        with tempfile.TemporaryDirectory(prefix="mcrcon_dl_") as tmp:
            tmp_path = Path(tmp)
            download_path = tmp_path / "asset"
            try:
                urllib.request.urlretrieve(url, str(download_path))
                if url.lower().endswith(".zip"):
                    archive_path = download_path.with_suffix(".zip")
                    download_path.replace(archive_path)
                    shutil.unpack_archive(str(archive_path), str(tmp_path))
                    exe_files = sorted(tmp_path.rglob("mcrcon.exe"))
                    if not exe_files:
                        raise FileNotFoundError("mcrcon.exe not found inside downloaded archive")
                    shutil.copy2(exe_files[0], destination)
                else:
                    shutil.copy2(download_path, destination)
                if destination.exists():
                    return destination
            except Exception as exc:  # pragma: no cover - network behavior
                last_error = exc
                continue

    if last_error is not None:
        raise RuntimeError(f"Failed to download mcrcon: {last_error}")
    raise RuntimeError("Failed to download mcrcon: unknown error")


def run_mcrcon(
    mcrcon_path: str,
    host: str,
    port: int,
    password: str,
    command: str,
    timeout_sec: int = 5,
) -> subprocess.CompletedProcess[str]:
    exe = Path(mcrcon_path).expanduser()
    if not exe.exists():
        raise FileNotFoundError(f"mcrcon executable not found: {exe}")
    if not host.strip():
        raise ValueError("RCON host is required.")
    if not password.strip():
        raise ValueError("RCON password is required.")
    if not command.strip():
        raise ValueError("RCON command is required.")
    if int(port) < 1 or int(port) > 65535:
        raise ValueError("RCON port must be in range 1-65535.")

    cmd = [
        str(exe),
        "-H",
        host.strip(),
        "-P",
        str(int(port)),
        "-p",
        password.strip(),
        command.strip(),
    ]
    return subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=max(1, int(timeout_sec)),
    )
