#!/usr/bin/env pwsh
# FastAPI + Next.js Development Starter
# Run from: cd D:\learn-everything-main && .\start-dev.ps1

# Unblock script if downloaded from internet
Unblock-File -ErrorAction SilentlyContinue -Path $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "=================================================="
Write-Host " FASTAPI + NEXT.JS DEVELOPMENT STARTER"
Write-Host "=================================================="
Write-Host ""
Write-Host "IMPORTANT: Follow these steps in SEPARATE PowerShell windows:"
Write-Host ""
Write-Host "-------------------------------------------"
Write-Host ""

Write-Host "WINDOW 1 (Backend):"
Write-Host "  cd D:\learn-everything-main\backend"
Write-Host "  .\kotaemon\.venv\Scripts\Activate.ps1"
Write-Host '  set OPENAI_API_KEY=your-key-here'
Write-Host "  uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000"
Write-Host "  -> Visit http://127.0.0.1:8000/docs"
Write-Host "  (Ctrl+C to stop)"
Write-Host ""

Write-Host "WINDOW 2 (Frontend):"
Write-Host "  cd D:\learn-everything-main\frontend"
Write-Host "  npm install"   # First install dependencies
Write-Host "  npm run dev"
Write-Host "  -> Visit http://127.0.0.1:3000"
Write-Host "  (Ctrl+C to stop)"
Write-Host ""

Write-Host "-------------------------------------------"
Write-Host ""
Write-Host "VSCode tip: Use \"Terminal -> New Terminal\" to switch windows"
Write-Host ""
Write-Host "=================================================="
Write-Host " Ready to start development!"
Write-Host "=================================================="