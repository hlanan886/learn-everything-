# PowerShell 启动脚本（run_backend.ps1）
# 用法：在 PowerShell 中运行 .\run_backend.ps1

$env:OPENAI_API_KEY = "test"
$env:DATABASE_URL = "sqlite:///./test_learning.db"

Write-Host "正在启动后端服务..." -ForegroundColor Green

# 从项目根目录运行
cd "$PSScriptRoot"
python -m uvicorn learning_engine.app:app --reload --port 8000
