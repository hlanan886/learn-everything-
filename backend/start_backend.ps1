# start_backend.ps1 - FastAPI 后端启动脚本 (PowerShell)
# 用法: .\start_backend.ps1

Write-Host "🚀 启动 LearnEverything 后端..." -ForegroundColor Cyan

cd $PSScriptRoot

# 检查 uvicorn 是否可用
try {
    uvicorn --version | Out-Null
} catch {
    Write-Warning "uvicorn 未安装，尝试安装中..."
    pip install uvicorn[standard] -q
}

# 启动后端
Write-Host "正在执行: uvicorn app.app:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor Yellow
uvicorn app.app:app --reload --host 0.0.0.0 --port 8000
