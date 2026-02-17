from __future__ import annotations

import importlib.util
import subprocess
import sys
from typing import Iterable


def _is_module_available(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def _ensure_pip() -> tuple[bool, str]:
    try:
        subprocess.check_output(
            [sys.executable, "-m", "pip", "--version"],
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return True, ""
    except Exception:
        try:
            out = subprocess.check_output(
                [sys.executable, "-m", "ensurepip", "--upgrade"],
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            return True, out.strip()
        except Exception as exc:
            return False, str(exc)


def _install_package(package_name: str) -> tuple[bool, str]:
    cmd = [sys.executable, "-m", "pip", "install", "--user", "--upgrade", package_name]
    try:
        out = subprocess.check_output(
            cmd,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return True, out.strip()
    except subprocess.CalledProcessError as exc:
        text = exc.output if isinstance(exc.output, str) else str(exc)
        return False, text.strip()
    except Exception as exc:
        return False, str(exc)


def ensure_runtime_dependencies(requirements: Iterable[tuple[str, str]]) -> tuple[bool, str]:
    missing: list[tuple[str, str]] = []
    for module_name, package_name in requirements:
        if not _is_module_available(module_name):
            missing.append((module_name, package_name))
    if not missing:
        return True, "dependencies already satisfied"

    ok, pip_note = _ensure_pip()
    if not ok:
        return (
            False,
            "pip bootstrap failed. Install dependencies manually with:\n"
            f"{sys.executable} -m pip install --user "
            + " ".join(pkg for _, pkg in missing),
        )

    log_lines: list[str] = []
    if pip_note:
        log_lines.append(pip_note)
    for module_name, package_name in missing:
        installed, out = _install_package(package_name)
        if not installed:
            return (
                False,
                f"Failed installing {package_name} for module {module_name}.\n"
                f"Run manually: {sys.executable} -m pip install --user --upgrade {package_name}\n"
                f"Details:\n{out}",
            )
        log_lines.append(f"installed {package_name}")

    still_missing = [m for m, _ in missing if not _is_module_available(m)]
    if still_missing:
        return (
            False,
            "Dependency install completed but import still failed for: " + ", ".join(still_missing),
        )
    return True, "\n".join(log_lines) if log_lines else "dependencies installed"
