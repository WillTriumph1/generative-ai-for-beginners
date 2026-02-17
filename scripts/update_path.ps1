# Update PATH to include Claude Code and UV directories (Windows)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Write-Host "Updating PATH to include Claude Code and UV directories..." -ForegroundColor Cyan

# Directories to add to user PATH
$PathEntries = @(
    # UV package manager (installed via pip or standalone installer)
    "$env:USERPROFILE\.local\bin",
    "$env:USERPROFILE\.cargo\bin",

    # Claude Code CLI
    "$env:USERPROFILE\.claude\bin",

    # Node.js local MCP server binaries
    "$env:USERPROFILE\.mcp\servers\node_modules\.bin"
)

# Get current user PATH
$CurrentPath = [System.Environment]::GetEnvironmentVariable("PATH", "User")
$PathArray = $CurrentPath -split ";" | Where-Object { $_ -ne "" }

$Added = @()
foreach ($Entry in $PathEntries) {
    if ($PathArray -notcontains $Entry) {
        $PathArray += $Entry
        $Added += $Entry
    } else {
        Write-Host "  Already in PATH: $Entry" -ForegroundColor DarkGray
    }
}

if ($Added.Count -gt 0) {
    $NewPath = ($PathArray | Select-Object -Unique) -join ";"
    [System.Environment]::SetEnvironmentVariable("PATH", $NewPath, "User")

    # Apply to current session as well
    $env:PATH = $NewPath + ";" + $env:PATH

    Write-Host ""
    Write-Host "Added to PATH:" -ForegroundColor Green
    $Added | ForEach-Object { Write-Host "  + $_" -ForegroundColor Green }
} else {
    Write-Host "All directories already present in PATH." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "PATH update complete. Restart your terminal for changes to take effect." -ForegroundColor Green
