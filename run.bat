@echo off
chcp 65001 >nul
title Learning Agent

cd /d "%~dp0"

REM Try portable python first
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" "%~dp0launcher.py"
) else (
    REM Use Kotaemon venv python
    "%~dp0kotaemon\.venv\Scripts\python.exe" "%~dp0launcher.py"
)

if errorlevel 1 pause
