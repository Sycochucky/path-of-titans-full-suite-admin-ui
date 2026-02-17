param(
  [switch]$OneFile
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
  Write-Error "PyInstaller not found. Install with: pip install pyinstaller"
}

if ($OneFile) {
  pyinstaller --noconfirm --clean --onefile --name PotAdminUI --add-data "data;data" pot_server_gui_ctk.py
} else {
  pyinstaller --noconfirm --clean --name PotAdminUI --add-data "data;data" pot_server_gui_ctk.py
}

Write-Host "Build complete. See dist/PotAdminUI"

