# Path of Titans Full-Suite Smart Control (One-Release)

## What changed
- Simplified UX pass for "full server manager" flow:
  - Runtime tab now emphasizes recommended actions (`Smart Start`, `Run Update`, `Start/Stop/Restart`).
  - Redundant runtime actions moved behind `Show Advanced Actions`.
  - Mods tab now uses canonical pipeline (catalog selection -> optional pack -> validate/fix -> write).
  - Advanced mod source import and raw text mode are collapsed by default.
  - Operations tab is grouped into `Common` vs `Advanced`.
- Added summary-first action banner:
  - `Summary` + `Why` are always visible.
  - `Details` are optional via toggle.
- Added UI `ActionError` contract to map runtime/service/mod failures to actionable next steps.
- Added runtime parsing for invalid UGC IDs:
  - detects `Invalid UGCDetails for Mod Id: UGC_*` lines
  - tracks unavailable mod IDs
  - one-click remove unavailable IDs from enabled list
- Legacy `pot_server_gui.py` is now a compatibility launcher to `pot_server_gui_ctk.py`.
- Added runtime orchestration modules:
  - `core/runtime_controller.py`
  - `core/health_monitor.py`
  - `core/recovery.py`
  - `core/command_builder.py`
  - `core/task_scheduler.py`
  - `core/mod_catalog.py`
  - `core/state_migrations.py`
- Refactored UI tab composition into `ui/tabs/*.py`.
- Added runtime mode-lock safety (`Hybrid Safe`, `Manual Only`, `Service Only`).
- Added watchdog health chips (state, PID, uptime, CPU, RAM).
- Added bounded auto-heal and startup timeline export.
- Expanded operations for nightly backup and weekly update tasks.
- Added full mod browser with category search, packs, and remote import.
- Added `Profiles & Backups` tab with retention cleanup.
- Extended NSSM service management with log path wiring and richer status.

## Security behavior
- Token source priority remains UI session field -> `AG_AUTH_TOKEN`.
- Token persistence is blocked for saved state/profile outputs.
- First-run scrub migration sanitizes leaked token values from existing local profile/state JSON (with backup copy).
- Redaction now covers token flags, env assignment forms, and JWT-like strings.

## Compatibility
- Output files remain compatible with previous version:
  - `Update.bat`
  - `Start.bat`
  - `Game.ini`
  - `GameUserSettings.ini`
  - `MOTD.txt`
  - `Rules.txt`

## Recommended rollout
1. Launch with `python .\pot_server_gui.py` (compat) or `python .\pot_server_gui_ctk.py`.
2. Validate generated files/diffs and runtime operations in staging.
3. Confirm service/manual mode-lock behavior on your host.
4. Build executable with `build_exe.ps1` once validated.
