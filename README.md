# Path of Titans Full-Suite Admin UI

Production-style Windows desktop manager for Path of Titans dedicated servers, focused on a fast default flow:

1. `Quick Setup`
2. `Smart Start`
3. `Manage Runtime + Mods + Service` from one UI

## Highlights

- CustomTkinter dark high-contrast interface with `Simple` and `Advanced` modes
- Smart runtime orchestration with crash-gated recovery and bounded retries
- One-click install/update/start workflows for `D:\PoT-Server` (or custom path)
- Full server controls: start, stop, restart, update, diagnostics, watchdog
- Mode-lock safety between manual runtime and NSSM service mode
- Mod workflow with catalog, packs, validation, and unavailable-mod cleanup
- Structured config catalog + optional raw INI studio for advanced override
- Backup/snapshot retention, profiles, task scheduling, and log export
- Token-safe design (`AG_AUTH_TOKEN`, redaction, no token persistence in saved profiles/state)

## Screens and Areas

- `Quick Start`
- `Runtime Control`
- `Gameplay & Rules`
- `Mods`
- `Config Catalog`
- `Raw INI Studio`
- `Operations`
- `Server Management`
- `RCON`
- `Database`
- `Logs & Export`
- `Profiles & Backups`

## Requirements

- Windows 10/11
- Python 3.12+ recommended
- `pip` available for dependency install
- Optional: NSSM for Windows service management

Install dependencies:

```powershell
python -m pip install -r .\requirements.txt
```

## Launch

Compatibility launcher:

```powershell
python .\pot_server_gui.py
```

Direct CTK launcher:

```powershell
python .\pot_server_gui_ctk.py
```

If `py` defaults to 3.13 and you keep 3.12 installed:

```powershell
py -3.12 .\pot_server_gui.py
```

## Quick Start Flow

1. Set install path (default `D:\PoT-Server`)
2. Paste hosting token and click `Save Token To Env`
3. Apply template
4. Run `Quick Setup + Install + Start` (or `Quick Setup`, then `Smart Start`)

## Security Model

- Token source priority: `session field -> user env -> process env`
- Auth token, RCON password, and remote database cache password are not persisted to `pot_server_gui_state.json` or profile JSON files
- Logs and command previews redact token/JWT-like values
- First-run migration sanitizes old leaked token fields in local state/profile files

## Files Generated on Host

- `D:\PoT-Server\Update.bat`
- `D:\PoT-Server\Start.bat`
- `D:\PoT-Server\PathOfTitans\Saved\Config\WindowsServer\Game.ini`
- `D:\PoT-Server\PathOfTitans\Saved\Config\WindowsServer\GameUserSettings.ini`
- `D:\PoT-Server\PathOfTitans\Saved\MOTD.txt`
- `D:\PoT-Server\PathOfTitans\Saved\Rules.txt`

## Keyboard Shortcuts

- `Ctrl+S`: write server files
- `Ctrl+Shift+S`: save UI settings/state only
- `Ctrl+U`: run update
- `Ctrl+Enter`: start server
- `Ctrl+L`: clear logs

## Developer Checks

- Viewport smoke check for narrow-width layout regressions:

```powershell
python .\tools\ui_viewport_smoke.py
```

## Packaging

- PyInstaller spec: `pot_server_gui_ctk.spec`
- Build helper: `build_exe.ps1`

## Troubleshooting

- If updater is missing, place `AlderonGamesCmd-Win64.exe` inside your install directory
- If service actions fail, run app as Administrator and verify NSSM path
- If token fails, re-save via GUI `Save Token To Env` (avoids Windows `setx` truncation issues)

## Project Layout

- `core/`: runtime, diagnostics, recovery, file writing, services, security
- `ui/`: app shell + tab modules
- `data/`: config catalog, mod catalog, mod packs
- `tests/`: runtime/config/mod behavior tests
