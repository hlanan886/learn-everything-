#!/usr/bin/env pwsh
# Frontend (Next.js) Development Starter for PowerShell
# Run from: .\start-frontend.ps1

# Unblock script if downloaded from internet
Unblock-File -ErrorAction SilentlyContinue -Path $MyInvocation.MyCommand.Path

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path $RootDir "frontend"
$EnvFile = Join-Path $FrontendDir ".env.local"

Write-Host ""
Write-Host "=========================================="
Write-Host " FRONTEND (Next.js) DEVELOPMENT STARTER"
Write-Host "=========================================="
Write-Host ""

# Check if we're in the root directory
if (-not (Test-Path (Join-Path $RootDir "backend"))) {
    Write-Host "Error: This script must be run from the project root directory!" -ForegroundColor Red
    Write-Host "Current location: $(Get-Location)" -ForegroundColor Yellow
    Write-Host "Expected root contains: backend/" -ForegroundColor Yellow
    exit 1
}

# Navigate to frontend directory
Set-Location $FrontendDir
Write-Host "Frontend directory: $FrontendDir" -ForegroundColor Cyan

# Check if env.local exists and set environment variables for this session
if (Test-Path $EnvFile) {
    Write-Host "Loading environment variables from .env.local..." -ForegroundColor Cyan

    Get-Content $EnvFile | Where-Object { $_ -match '^\w+=$' -and $_ -notmatch '^#' } | ForEach-Object {
        $line = $_.Trim()
        $parts = $line -split '=', 2
        $varName = $parts[0].Trim()
        $varValue = ($parts[1]).Trim().Trim('"', "'")

        # Set environment variable using correct PowerShell syntax
        Set-Item Env:"$varName" "$varValue"
        Write-Host "  Setting $varName=$varValue" -ForegroundColor DarkGreen
    }
} else {
    Write-Host ".env.local not found, using defaults..." -ForegroundColor Yellow
}

# Ensure default values if not set (using environment variable check)
if (!$env:NEXT_PUBLIC_API_BASE_URL) {
    $env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:8000"
    Write-Host "  Setting default NEXT_PUBLIC_API_BASE_URL=$env:NEXT_PUBLIC_API_BASE_URL" -ForegroundColor DarkGreen
}

if (!$env:NEXT_PUBLIC_FRONTEND_URL) {
    $env:NEXT_PUBLIC_FRONTEND_URL = "http://localhost:3000"
    Write-Host "  Setting default NEXT_PUBLIC_FRONTEND_URL=$env:NEXT_PUBLIC_FRONTEND_URL" -ForegroundColor DarkGreen
}

if (!$env:NODE_ENV) {
    $env:NODE_ENV = "development"
    Write-Host "  Setting default NODE_ENV=$env:NODE_ENV" -ForegroundColor DarkGreen
}

# Verify node and npm are available
if (!(Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Node.js is not installed or not in PATH!" -ForegroundColor Red
    exit 1
}

if (!(Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "Error: npm is not installed!" -ForegroundColor Red
    exit 1
}

Write-Host "Node version: $(node --version)" -ForegroundColor Green
Write-Host "npm version: $(npm --version)" -ForegroundColor Green

# Check node_modules exists, install if needed
$nodeModulesDir = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $nodeModulesDir)) {
    Write-Host "Installing dependencies..." -ForegroundColor Cyan
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install dependencies!" -ForegroundColor Red
        exit 1
    }
}

# Start frontend development server
Write-Host ""
Write-Host "Starting Next.js development server on port 3000..." -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow

npm run dev
$exitCode = $LASTEXITCODE

if ($exitCode -eq 0) {
    Write-Host "Frontend stopped normally." -ForegroundColor Green
} else {
    Write-Host "Frontend stopped with exit code: $exitCode" -ForegroundColor Red
}

exit $exitCode
