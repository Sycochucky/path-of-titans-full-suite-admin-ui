from __future__ import annotations

from pathlib import Path

from core.config_model import ServerConfig
from core.security import resolve_auth_token


def resolve_token_for_command(ui_token: str) -> str:
    return resolve_auth_token(ui_token)


def build_update_command(cfg: ServerConfig, token: str, use_env_only: bool = True) -> list[str]:
    install_dir = Path(cfg.install_dir).expanduser()
    if not install_dir.is_absolute():
        install_dir = install_dir.resolve()
    updater = str(install_dir / "AlderonGamesCmd-Win64.exe")
    cmd = [
        updater,
        "--game",
        "path-of-titans",
        "--server",
        "true",
        "--beta-branch",
        str(cfg.beta_branch),
        "--install-dir",
        str(install_dir),
    ]
    # AG CLI supports AG_AUTH_TOKEN env flow; keep explicit token fallback when requested.
    if token and not use_env_only:
        cmd.extend(["--auth-token", token])
    return cmd


def build_server_command(cfg: ServerConfig, token: str, include_auth_arg: bool = False) -> list[str]:
    install_dir = Path(cfg.install_dir).expanduser()
    if not install_dir.is_absolute():
        install_dir = install_dir.resolve()
    exe = (
        install_dir
        / "PathOfTitans"
        / "Binaries"
        / "Win64"
        / "PathOfTitansServer-Win64-Shipping.exe"
    )
    cmd = [
        str(exe),
        str(cfg.server_map).strip() or "Gondwa",
        f"-Port={cfg.port}",
        f"-BranchKey={cfg.beta_branch}",
        "-log",
        f"-ServerGUID={cfg.server_guid}",
        f"-Database={cfg.database}",
    ]
    if include_auth_arg and token:
        cmd.append(f"-AuthToken={token}")
    if str(cfg.rcon_password).strip():
        cmd.append(f"-RconPassword={cfg.rcon_password}")
        cmd.append(f"-RconPort={cfg.rcon_port}")
    if cfg.extra_launch_args.strip():
        cmd.extend(cfg.extra_launch_args.split())
    return cmd
