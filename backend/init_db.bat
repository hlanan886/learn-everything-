:: init_db.bat - 后端数据库初始化脚本 (Windows)
@echo off
cd /d %~dp0
echo 正在初始化数据库表...
python init_db.py
if ERRORLEVEL 1 (
    echo ❌ 数据库初始化失败！
    pause
    exit /b 1
)
echo 数据库初始化完成！
pause
