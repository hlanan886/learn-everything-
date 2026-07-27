#!/usr/bin/env pwsh
#===============================================================================
# FastAPI + Next.js 一键启动脚本
# 功能：提示用户分别在后端和前端目录运行开发服务器
# 使用方法：在 D:\learn-everything-main 目录下执行 .\start-dev.ps1
#===============================================================================

Set-Location $PSShellRoot\learn-everything-main

#-------------------------------------------------------------------------------
# 检查虚拟环境
#-------------------------------------------------------------------------------
if (-not (Test-Path ".\venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    python -m venv venv
    Write-Host "✅ Virtual environment created!" -ForegroundColor Green
} else {
    Write-Host "⚠️ Virtual environment already exists" -ForegroundColor Yellow
}

#-------------------------------------------------------------------------------
# 显示启动指南
#-------------------------------------------------------------------------------
Write-Host "==================================================================" -ForegroundColor Green
Write-Host " 🚀 FastAPI + Next.js Development Starter" -ForegroundColor Green
Write-Host "=================================================================="

Write-Host "`n📋 Please follow these steps:" -ForegroundColor Cyan
Write-Host "──────────────────────────────────────────────────────────────────────"

Write-Host "`n🔴 Terminal A (Backend - FastAPI) - Open a NEW PowerShell window:" -ForegroundColor Red
Write-Host "  cd D:\learn-everything-main\backend"
Write-Host "  .\venv\Scripts\Activate.ps1"
Write-Host "  uvicorn app:app --reload"
Write-Host "  -> Visit: http://127.0.0.1:8000/docs (Swagger API Docs)"
Write-Host "  -> Health check: http://127.0.0.1:8000/health"
Write-Host "  (Press Ctrl+C to stop service)"

Write-Host "`n🔵 Terminal B (Frontend - Next.js) - Open ANOTHER PowerShell window:" -ForegroundColor Blue
Write-Host "  cd D:\learn-everything-main\frontend"
Write-Host "  npm run dev"   # or yarn dev / pnpm dev
Write-Host "  -> Visit: http://127.0.0.1:3000"
Write-Host "  (Press Ctrl+C to stop service)"

Write-Host "`n──────────────────────────────────────────────────────────────────────"
Write-Host "`n💡 VSCode tip: Use "Terminal → New Terminal" to quickly switch windows"

Write-Host "==================================================================" -ForegroundColor Green
Write-Host " ✅ Ready to start your development!" -ForegroundColor Green
Write-Host "=================================================================="
