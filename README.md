# Generative AI for Beginners

A beginner's guide to Generative AI with hands-on lessons and examples.

## Prerequisites

- Python 3.10+
- Node.js 18+ (for MCP servers)
- Git

## Setup

### 1. Install UV Python Package Manager

UV is a fast Python package manager used in this project.

**Linux/macOS:**
```bash
bash scripts/install_uv.sh
```

**Windows (PowerShell):**
```powershell
.\scripts\install_uv.ps1
```

Manual installation:
```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Install MCP Servers (Windows)

MCP (Model Context Protocol) servers enable AI tools like Claude to interact with local resources.

```powershell
.\scripts\install_mcp_windows.ps1
```

### 3. Update PATH

Add Claude Code and UV directories to your system PATH.

**Linux/macOS:**
```bash
bash scripts/update_path.sh
source ~/.bashrc  # or ~/.zshrc
```

**Windows (PowerShell):**
```powershell
.\scripts\update_path.ps1
```

### 4. Install Project Dependencies

```bash
# Create virtual environment and install dependencies
uv venv .venv

# Activate virtual environment
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate       # Windows

# Install dependencies
uv pip install -e ".[dev]"
```

## Project Structure

```
generative-ai-for-beginners/
├── scripts/
│   ├── install_uv.sh          # UV installer (Linux/macOS)
│   ├── install_uv.ps1         # UV installer (Windows)
│   ├── install_mcp_windows.ps1 # MCP server installer (Windows)
│   ├── update_path.sh         # PATH updater (Linux/macOS)
│   └── update_path.ps1        # PATH updater (Windows)
├── pyproject.toml             # Project configuration and dependencies
└── README.md
```

## Environment Variables

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```
