#!/usr/bin/env bash
# Install UV Python package manager and set up the project environment

set -e

echo "Installing UV Python package manager..."

# Install UV using the official installer
curl -LsSf https://astral.sh/uv/install.sh | sh

# Add UV to PATH for the current session
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"

echo "UV installed successfully."
echo "UV version: $(uv --version)"

echo ""
echo "Creating virtual environment and installing dependencies..."
uv venv .venv
uv pip install -e ".[dev]"

echo ""
echo "Setup complete! Activate the virtual environment with:"
echo "  source .venv/bin/activate  (Linux/macOS)"
echo "  .venv\\Scripts\\activate     (Windows)"
