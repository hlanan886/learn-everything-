@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

:: ========================================
::   LearnEverything 一键启动器 (Windows)
::   用法: 双击此文件
:: ========================================

echo ========================================
echo   LearnEverything 全栈开发启动器
echo ========================================
echo.

set PROJECT_DIR=%~dp0

:: Step 1: 检查 Python 虚拟环境
echo [1/4] 🔍 检查 Python 虚拟环境...
if exist "%PROJECT_DIR%.venv\Scripts\python.exe" (
    set PYTHON=%PROJECT_DIR%.venv\Scripts\python.exe
    echo    使用现有虚拟环境: .venv
) else (
    echo    未检测到虚拟环境，创建中...
    python -m venv "%PROJECT_DIR%.venv"
    set PYTHON=%PROJECT_DIR%.venv\Scripts\python.exe
    echo    ✅ 虚拟环境已创建
)
echo.

:: Step 2: 初始化数据库
:: 安装后端依赖
echo 📦 安装后端依赖...
if exist "backend\requirements.txt" (
    %PYTHON% -m pip install -r backend\requirements.txt >nul 2>&1
) else (
    if exist "backend\requirements.in" (
        %PYTHON% -m pip install -r backend\requirements.in >nul 2>&1
    )
)
echo     ✅ 后端依赖已安装
echo.

echo [2/4] 🗄️ 初始化数据库表...
cd /d "%PROJECT_DIR%backend"
%PYTHON% init_db.py
if ERRORLEVEL 1 (
    echo ❌ 数据库初始化失败！
    pause
    exit /b 1
)
echo.

:: Step 3: 启动后端 (后台新窗口)
echo [3/4] 🚀 启动后端服务 (FastAPI)...
start "LearnEverything-Backend" cmd /k "cd /d "%PROJECT_DIR%" && "%PYTHON%" -m uvicorn backend.run:app --reload --host 0.0.0.0 --port 8000"
timeout /t 3 /nobreak >nul
echo.

:: Step 4: 启动前端
echo [4/4] 🚀 启动前端服务 (Next.js)...
cd /d "%PROJECT_DIR%frontend"
call npm run dev

endlocal