#!/bin/bash
#
# Note Manager Uninstallation Script
# Removes global console commands and optionally cleans up config files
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
CONFIG_DIR="$HOME/.note-app-files"

echo -e "${BLUE}🗑️  Note Manager Uninstallation${NC}"
echo "===================================="
echo

# Check if commands exist
NOTE_EXISTS=false
DAEMON_EXISTS=false

if [[ -f "$INSTALL_DIR/note" ]]; then
    NOTE_EXISTS=true
fi

if [[ -f "$INSTALL_DIR/note-daemon" ]]; then
    DAEMON_EXISTS=true
fi

if [[ "$NOTE_EXISTS" == false && "$DAEMON_EXISTS" == false ]]; then
    echo -e "${YELLOW}⚠️  No Note Manager commands found to uninstall${NC}"
    echo "Commands checked:"
    echo "  - $INSTALL_DIR/note"
    echo "  - $INSTALL_DIR/note-daemon"
    echo
    echo "Maybe they were already uninstalled?"
    exit 0
fi

# Show what will be removed
echo "The following will be removed:"
if [[ "$NOTE_EXISTS" == true ]]; then
    echo -e "  ${RED}✗${NC} $INSTALL_DIR/note"
fi
if [[ "$DAEMON_EXISTS" == true ]]; then
    echo -e "  ${RED}✗${NC} $INSTALL_DIR/note-daemon"
fi
echo

# Ask for confirmation
echo -e "${YELLOW}❓ Remove Note Manager commands? (y/N)${NC}"
read -r response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
    echo "Uninstallation cancelled."
    exit 0
fi

# Stop daemon if running
if command -v note-daemon >/dev/null 2>&1; then
    echo "Checking if daemon is running..."
    if note-daemon --status | grep -q "running" 2>/dev/null; then
        echo -e "${YELLOW}⏹️  Stopping running daemon...${NC}"
        note-daemon --stop || true
    fi
fi

# Remove commands
echo "Removing global commands..."

if [[ "$NOTE_EXISTS" == true ]]; then
    if sudo rm -f "$INSTALL_DIR/note"; then
        echo -e "${GREEN}✓${NC} Removed 'note' command"
    else
        echo -e "${RED}❌ Failed to remove 'note' command${NC}"
    fi
fi

if [[ "$DAEMON_EXISTS" == true ]]; then
    if sudo rm -f "$INSTALL_DIR/note-daemon"; then
        echo -e "${GREEN}✓${NC} Removed 'note-daemon' command"
    else
        echo -e "${RED}❌ Failed to remove 'note-daemon' command${NC}"
    fi
fi

# Ask about config files
echo
if [[ -d "$CONFIG_DIR" ]]; then
    echo -e "${BLUE}📁 Configuration directory found: $CONFIG_DIR${NC}"
    echo "This contains:"
    echo "  - Your notes data"
    echo "  - Configuration files"
    echo "  - Sync state"
    echo
    echo -e "${YELLOW}❓ Remove configuration and data files? (y/N)${NC}"
    echo -e "${RED}⚠️  WARNING: This will delete all your notes!${NC}"
    read -r config_response
    
    if [[ "$config_response" =~ ^[Yy]$ ]]; then
        if rm -rf "$CONFIG_DIR"; then
            echo -e "${GREEN}✓${NC} Removed configuration directory"
        else
            echo -e "${RED}❌ Failed to remove configuration directory${NC}"
        fi
    else
        echo -e "${BLUE}📦 Configuration preserved at: $CONFIG_DIR${NC}"
        echo "Your notes and settings are still available for future use."
    fi
else
    echo -e "${BLUE}📁 No configuration directory found${NC}"
fi

echo
echo -e "${GREEN}🎉 Uninstallation completed!${NC}"

# Verify removal
echo
echo "Verifying removal..."
if command -v note >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  'note' command still found: $(which note)${NC}"
    echo "You may need to restart your terminal or check other PATH locations."
else
    echo -e "${GREEN}✓${NC} 'note' command removed successfully"
fi

if command -v note-daemon >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  'note-daemon' command still found: $(which note-daemon)${NC}"
    echo "You may need to restart your terminal or check other PATH locations."
else
    echo -e "${GREEN}✓${NC} 'note-daemon' command removed successfully"
fi

echo
echo -e "${BLUE}📝 Thank you for using Note Manager!${NC}"
echo

# Offer to show backup location if config preserved
if [[ -d "$CONFIG_DIR" && ! "$config_response" =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}💾 Your data is preserved at: $CONFIG_DIR${NC}"
    echo "To completely remove everything later:"
    echo "  rm -rf $CONFIG_DIR"
    echo
fi

echo "Uninstallation complete! 👋"