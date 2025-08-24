#!/bin/bash
#
# Note Manager Installation Script
# Creates global console commands for 'note' and 'note-daemon'
#

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIR="/usr/local/bin"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NOTE_SCRIPT="$PROJECT_DIR/note.py"
DAEMON_SCRIPT="$PROJECT_DIR/note-daemon.py"

echo -e "${BLUE}📝 Note Manager Installation${NC}"
echo "=================================="
echo

# Check if scripts exist
if [[ ! -f "$NOTE_SCRIPT" ]]; then
    echo -e "${RED}❌ Error: note.py not found in project directory${NC}"
    exit 1
fi

if [[ ! -f "$DAEMON_SCRIPT" ]]; then
    echo -e "${RED}❌ Error: note-daemon.py not found in project directory${NC}"
    exit 1
fi

# Check if install directory is writable (or if we can use sudo)
if [[ ! -w "$INSTALL_DIR" ]]; then
    echo -e "${YELLOW}⚠️  Admin privileges required to install to $INSTALL_DIR${NC}"
    echo "This script will use 'sudo' to create symlinks."
    echo
fi

# Make scripts executable
echo "Making scripts executable..."
chmod +x "$NOTE_SCRIPT" "$DAEMON_SCRIPT"

# Create symlinks
echo "Creating global console commands..."

# Install note command
if sudo ln -sf "$NOTE_SCRIPT" "$INSTALL_DIR/note"; then
    echo -e "${GREEN}✓${NC} Installed 'note' command"
else
    echo -e "${RED}❌ Failed to install 'note' command${NC}"
    exit 1
fi

# Install note-daemon command
if sudo ln -sf "$DAEMON_SCRIPT" "$INSTALL_DIR/note-daemon"; then
    echo -e "${GREEN}✓${NC} Installed 'note-daemon' command"
else
    echo -e "${RED}❌ Failed to install 'note-daemon' command${NC}"
    exit 1
fi

echo
echo -e "${GREEN}🎉 Installation completed successfully!${NC}"
echo

# Verify installation
echo "Verifying installation..."
if command -v note >/dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} 'note' command available: $(which note)"
else
    echo -e "${RED}❌ 'note' command not found in PATH${NC}"
fi

if command -v note-daemon >/dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} 'note-daemon' command available: $(which note-daemon)"
else
    echo -e "${RED}❌ 'note-daemon' command not found in PATH${NC}"
fi

echo
echo -e "${BLUE}📋 Quick Start:${NC}"
echo "  note \"Your first note\""
echo "  note today"
echo "  note-daemon --status"
echo

echo -e "${BLUE}📖 Setup Configuration:${NC}"
echo "  mkdir -p ~/.note-app-files"
echo "  cp config-examples/notes-config.json ~/.note-app-files/"
echo "  # Edit ~/.note-app-files/notes-config.json for Telegram bot (optional)"
echo

echo -e "${BLUE}🚀 For Telegram Integration:${NC}"
echo "  1. Configure bot token in ~/.note-app-files/notes-config.json"
echo "  2. Start daemon: note-daemon --start"
echo "  3. Check status: note-daemon --status"
echo

echo -e "${YELLOW}📝 Note: If commands are not found, you may need to restart your terminal${NC}"
echo -e "${YELLOW}     or run: source ~/.bashrc (or ~/.zshrc)${NC}"
echo

echo "Installation complete! 🚀"