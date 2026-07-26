@echo off
chcp 65001 >nul
title Learning Agent - Environment Setup

REM Use D: drive for uv cache to avoid C: disk full issues
set UV_CACHE_DIR=D:\uv-cache

echo ============================================================
echo   Learning Agent - Initial Setup
echo   (Requires internet, estimated 5-15 minutes)
echo   Cache dir: %UV_CACHE_DIR%
echo ============================================================
echo.

REM Check uv
where uv >nul 2>&1
if errorlevel 1 (
    echo [Installing] uv not found, installing uv package manager...
    powershell -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    if errorlevel 1 (
        echo [ERROR] uv installation failed, please install manually: https://docs.astral.sh/uv/
        pause
        exit /b 1
    )
    refreshenv >nul 2>&1
)

echo.
echo [1/3] Creating Kotaemon Python virtual environment and installing dependencies (this takes the longest)...
cd /d "%~dp0kotaemon"
set UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
uv sync --python 3.11 --index-url https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo [ERROR] Dependency installation failed
    pause
    exit /b 1
)

echo.
echo [2/3] Installing FSRS spaced repetition library...
set VIRTUAL_ENV=%cd%\.venv
uv pip install fsrs pywebview --index-url https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo [WARNING] pywebview install failed, will fallback to browser mode
    set VIRTUAL_ENV=%cd%\.venv
    uv pip install fsrs --index-url https://pypi.tuna.tsinghua.edu.cn/simple
)

echo.
echo [3/3] Setup complete!
echo.
echo Next step: Double-click run.bat to start the app
echo.
pause
