$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$venvDir = Join-Path $PSScriptRoot '.venv-build'
$pythonExe = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) {
  python -m venv $venvDir
}

& $pythonExe -m pip install --disable-pip-version-check -r requirements-build.txt
& $pythonExe -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --console `
  --uac-admin `
  --name 'Snipaste一键流程' `
  --collect-all pywinauto `
  one_click_main.py
Write-Host "构建完成: $PSScriptRoot\dist\Snipaste一键流程.exe"
