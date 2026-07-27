@echo off
chcp 65001 >nul
title Learning Agent

cd /d "%~dp0"

echo ============================================================
echo   学习 Agent - 启动中
echo   (首次需 60-120 秒加载，请耐心等待)
echo ============================================================
echo.

REM 设置环境变量
set PYTHONPATH=%~dp0
set GRADIO_SERVER_NAME=127.0.0.1
set GRADIO_SERVER_PORT=7860
set COHERE_API_KEY=placeholder-key-1234567890
set VOYAGE_API_KEY=placeholder-key-1234567890
set MISTRAL_API_KEY=placeholder-key-1234567890
set GOOGLE_API_KEY=placeholder-key-1234567890
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1
set PYTHONDONTWRITEBYTECODE=1

REM 用 Kotaemon venv 的 python 启动 custom_app.py
"%~dp0kotaemon\.venv\Scripts\python.exe" "%~dp0custom_app.py"

if errorlevel 1 (
    echo.
    echo [错误] 启动失败，请检查上方日志
    echo 首次使用请先运行 setup.bat 初始化环境
    pause
)
