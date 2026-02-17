#!/usr/bin/env bash
# Update PATH to include Claude Code and UV directories (Linux/macOS)

set -e

SHELL_RC=""
if [ -n "$ZSH_VERSION" ] || [ "$SHELL" = "/bin/zsh" ]; then
    SHELL_RC="$HOME/.zshrc"
elif [ -n "$BASH_VERSION" ] || [ "$SHELL" = "/bin/bash" ]; then
    SHELL_RC="$HOME/.bashrc"
else
    SHELL_RC="$HOME/.profile"
fi

echo "Updating PATH in $SHELL_RC ..."

# Block to add to shell config
read -r -d '' PATH_BLOCK << 'EOF'

# --- Claude Code & UV PATH configuration ---
# UV package manager
export PATH="$HOME/.cargo/bin:$PATH"
export PATH="$HOME/.local/bin:$PATH"

# Claude Code CLI
export PATH="$HOME/.claude/bin:$PATH"

# Node.js local binaries (for MCP servers)
export PATH="$HOME/.mcp/servers/node_modules/.bin:$PATH"
# --- end Claude Code & UV PATH configuration ---
EOF

# Only add if not already present
if ! grep -q "Claude Code & UV PATH configuration" "$SHELL_RC" 2>/dev/null; then
    echo "$PATH_BLOCK" >> "$SHELL_RC"
    echo "PATH entries added to $SHELL_RC"
else
    echo "PATH entries already present in $SHELL_RC — skipping."
fi

# Apply for current session
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$HOME/.claude/bin:$HOME/.mcp/servers/node_modules/.bin:$PATH"

echo ""
echo "PATH update complete. Reload your shell or run:"
echo "  source $SHELL_RC"
