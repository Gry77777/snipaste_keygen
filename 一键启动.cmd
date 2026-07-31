@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  set "PY=python"
) else (
  set "PY=py -3"
)
%PY% -c "import cryptography, pywinauto" >nul 2>nul
if errorlevel 1 (
  echo [准备] 首次运行，正在安装本地依赖……
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [失败] 依赖安装失败。
    pause
    exit /b 1
  )
)
%PY% one_click_main.py --message-box %*
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
