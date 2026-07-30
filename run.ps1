# run.ps1 - LearnEverything 一键启动器 (Windows PowerShell)
# 用法: 右键 "使用 PowerShell 运行" 或 .\run.ps1

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  LearnEverything 全栈开发启动器" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: 检查虚拟环境并安装后端依赖
Write-Host "[1/4] 🔍 检查 Python 虚拟环境..." -ForegroundColor Yellow
$venvPath = Join-Path $ProjectRoot ".venv"
if (Test-Path (Join-Path $venvPath "Scripts\python.exe")) {
    $python = Join-Path $venvPath "Scripts\python.exe"
    Write-Host "    使用现有虚拟环境: .venv" -ForegroundColor Green
} else {
    Write-Host "    未检测到虚拟环境，创建中..." -ForegroundColor Yellow
    python -m venv $venvPath
    $python = Join-Path $venvPath "Scripts\python.exe"
    Write-Host "    ✅ 虚拟环境已创建" -ForegroundColor Green
}

# 安装后端依赖（优先使用 requirements.txt，回退到 requirements.in）
$reqFile = Join-Path $ProjectRoot "backend\requirements.txt"
if (-not (Test-Path $reqFile)) {
    $reqFile = Join-Path $ProjectRoot "backend\requirements.in"
}
if (Test-Path $reqFile) {
    Write-Host ""
    Write-Host "📦 安装后端依赖..." -ForegroundColor Yellow
    & $python -m pip install -r $reqFile 2>&1 | Out-Null
    Write-Host "    ✅ 后端依赖已安装 ($(Split-Path $reqFile -Leaf))" -ForegroundColor Green
}

# Step 2: 初始化数据库
Write-Host ""
Write-Host "[2/4] 🗄️ 初始化数据库表..." -ForegroundColor Yellow
Set-Location (Join-Path $ProjectRoot "backend")
& $python init_db.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 数据库初始化失败！" -ForegroundColor Red
    Read-Host "按 Enter 退出"
    exit 1
}
Write-Host "    ✅ 数据库已初始化" -ForegroundColor Green

# Step 3: 启动后端（独立窗口）
Write-Host ""
Write-Host "[3/4] 🚀 启动后端服务 (FastAPI)..." -ForegroundColor Yellow
$backendJob = Start-Process -WindowStyle Normal -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "cd '$ProjectRoot'; & '$python' -m uvicorn backend.run:app --reload --host 0.0.0.0 --port 8000" -PassThru
Write-Host "    后端 PID: $($backendJob.Id)" -ForegroundColor Green
Start-Sleep -Seconds 3

# Step 4: 启动前端
Write-Host ""
Write-Host "[4/4] 🚀 启动前端服务 (Next.js)..." -ForegroundColor Yellow
Set-Location (Join-Path $ProjectRoot "frontend")

# 检查 node_modules
if (-not (Test-Path "node_modules")) {
    Write-Host "    安装前端依赖..." -ForegroundColor Yellow
    npm install
}

npm run dev

Write-Host ""
Write-Host "✅ 所有服务已启动！" -ForegroundColor Green
Write-Host "  前端: http://localhost:3000" -ForegroundColor Cyan
Write-Host "  后端: http://localhost:8000" -ForegroundColor Cyan
Write-Host "  API文档: http://localhost:8000/api/docs" -ForegroundColor Cyan
