# Install MCP (Model Context Protocol) servers locally on Windows
# This script sets up MCP servers for use with Claude and other AI tools

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Write-Host "Installing MCP servers locally on Windows..." -ForegroundColor Cyan

# Ensure Node.js is available (required for most MCP servers)
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Error "Node.js is required but not installed. Install from https://nodejs.org"
    exit 1
}

Write-Host "Node.js version: $(node --version)"
Write-Host "npm version: $(npm --version)"

# Create local MCP installation directory
$McpDir = "$env:USERPROFILE\.mcp"
New-Item -ItemType Directory -Force -Path $McpDir | Out-Null
New-Item -ItemType Directory -Force -Path "$McpDir\servers" | Out-Null

Write-Host ""
Write-Host "Installing common MCP servers..." -ForegroundColor Cyan

# Install filesystem MCP server
Write-Host "  - Installing @modelcontextprotocol/server-filesystem..."
npm install --prefix "$McpDir\servers" @modelcontextprotocol/server-filesystem

# Install memory MCP server
Write-Host "  - Installing @modelcontextprotocol/server-memory..."
npm install --prefix "$McpDir\servers" @modelcontextprotocol/server-memory

# Install fetch MCP server (for web content)
Write-Host "  - Installing @modelcontextprotocol/server-fetch..."
npm install --prefix "$McpDir\servers" @modelcontextprotocol/server-fetch

Write-Host ""
Write-Host "Creating Claude MCP configuration..." -ForegroundColor Cyan

# Create Claude Desktop config directory if it doesn't exist
$ClaudeConfigDir = "$env:APPDATA\Claude"
New-Item -ItemType Directory -Force -Path $ClaudeConfigDir | Out-Null

# Generate MCP config for Claude Desktop
$McpConfig = @{
    mcpServers = @{
        filesystem = @{
            command = "node"
            args    = @("$McpDir\servers\node_modules\@modelcontextprotocol\server-filesystem\dist\index.js", "$env:USERPROFILE")
        }
        memory     = @{
            command = "node"
            args    = @("$McpDir\servers\node_modules\@modelcontextprotocol\server-memory\dist\index.js")
        }
        fetch      = @{
            command = "node"
            args    = @("$McpDir\servers\node_modules\@modelcontextprotocol\server-fetch\dist\index.js")
        }
    }
} | ConvertTo-Json -Depth 10

$McpConfig | Out-File -FilePath "$ClaudeConfigDir\claude_desktop_config.json" -Encoding UTF8

Write-Host "MCP configuration saved to: $ClaudeConfigDir\claude_desktop_config.json" -ForegroundColor Green
Write-Host ""
Write-Host "MCP installation complete!" -ForegroundColor Green
Write-Host "Restart Claude Desktop to apply MCP server configuration."
