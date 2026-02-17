# Install UV Python package manager on Windows and set up the project environment

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Write-Host "Installing UV Python package manager..." -ForegroundColor Cyan

# Install UV using the official Windows installer
Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression

# Refresh PATH to include UV installation directory
$env:PATH = [System.Environment]::GetEnvironmentVariable("PATH", "User") + ";" + $env:PATH

Write-Host "UV installed successfully." -ForegroundColor Green
Write-Host "UV version: $(uv --version)"

Write-Host ""
Write-Host "Creating virtual environment and installing dependencies..." -ForegroundColor Cyan
uv venv .venv
uv pip install -e ".[dev]"

Write-Host ""
Write-Host "Setup complete! Activate the virtual environment with:" -ForegroundColor Green
Write-Host "  .venv\Scripts\activate"
