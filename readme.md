# Console Note Manager

A modular, extensible note-taking system designed for busy managers and developers. Features a clean command-line interface, Telegram bot integration, and background sync capabilities.

## Features

- **Lightning Fast**: Add notes in seconds from terminal or Telegram
- **Smart Time Navigation**: View notes by day, week, or time offsets
- **Multi-line Support**: Capture detailed notes with proper formatting
- **Powerful Search**: Find notes by content or date
- **Week View**: See your notes organized by day with empty days shown
- **Telegram Integration**: Send messages to your bot to create notes automatically
- **Background Sync**: Daemon automatically syncs from multiple sources
- **Modular Architecture**: Extensible design for new storage and sync providers
- **Warning System**: Alerts for sync issues, unauthorized access, and stale data

## Architecture

The application follows a clean, modular architecture:

```
note_manager/
├── models/note.py              # Note data model
├── storage/                    # Storage backends (JSON, future: SQLite, Cloud)
├── sync/                       # Sync providers (Telegram, future: WhatsApp, Slack)
├── core/                       # Business logic and configuration
├── cli/                        # Command-line interfaces
├── formatting/                 # Output formatting
├── daemon/                     # Background sync daemon
└── main.py                     # Main entry point
```

## Installation

### Quick Install (Recommended)
```bash
# Clone the repository
git clone https://github.com/yourrepo/note-manager.git
cd note-manager

# Run the installation script
./install.sh
```

The installation script will:
- Make scripts executable
- Create global `note` and `note-daemon` commands
- Verify installation
- Show quick start instructions

### Manual Installation
If you prefer manual setup:
```bash
# Make scripts executable
chmod +x note.py note-daemon.py

# Create global symlinks
sudo ln -sf $(pwd)/note.py /usr/local/bin/note
sudo ln -sf $(pwd)/note-daemon.py /usr/local/bin/note-daemon
```

### Verify Installation
```bash
note -?                  # Show note commands help
note-daemon -?          # Show daemon commands help
which note               # Should show /usr/local/bin/note
which note-daemon        # Should show /usr/local/bin/note-daemon
```

### Uninstallation
To completely remove Note Manager:
```bash
./uninstall.sh
```
The uninstall script will remove commands and optionally clean up your data.

## Quick Start

### Basic Note Taking
```bash
# Add a quick note
note "Remember to review the deployment pipeline"

# Add a multi-line note
note "Team meeting notes:
- Frontend team needs 2 more developers
- Backend API deadline moved to next Friday
- Design system v2 ready for review"

# View today's notes
note today

# View this week's notes (organized by day)
note week
```

### Telegram Bot Setup (Optional)

1. **Create a Telegram Bot**:
   - Message [@BotFather](https://t.me/botfather) on Telegram
   - Create a new bot with `/newbot`
   - Save the bot token

2. **Get Your User ID**:
   - Message [@userinfobot](https://t.me/userinfobot) to get your user ID

3. **Configure the App**:
   ```bash
   # Copy config template (done automatically by install.sh)
   mkdir -p ~/.note-app-files
   cp config-examples/notes-config.json ~/.note-app-files/notes-config.json
   
   # Edit with your credentials
   nano ~/.note-app-files/notes-config.json
   
   # Set enabled: true and add your bot_token and allowed_user_id
   ```

4. **Start Background Sync**:
   ```bash
   note-daemon --start     # Start daemon
   note-daemon --status    # Check status
   ```

5. **Test Integration**:
   - Send a message to your bot on Telegram
   - Run `note sync` or wait for daemon to sync
   - Check with `note today`

## Usage

### Core Note Commands

```bash
# Adding Notes
note "Your note here"                    # Quick shorthand
note add "Multi-line note with
proper formatting"                       # Explicit add command

# Viewing Notes
note list                                # Recent notes (last 20)
note today                              # Today's notes
note today~1                            # Yesterday's notes
note today~3                            # Notes from 3 days ago
note week                               # Current week (Monday-Sunday)
note week~1                             # Last week
note week~2                             # 2 weeks ago

# Searching
note search "meeting"                    # Search by content
note search "standup"                   # Case-insensitive search
note filter --date 2025-08-23          # Filter by specific date

# Sync Commands (NEW)
note sync                               # Sync all enabled providers
note sync --provider telegram          # Sync specific provider only
note status                             # Show sync status and warnings

# Help
note -?                                 # Show help
```

### Daemon Commands (NEW)

```bash
# Daemon Control
note-daemon --start                     # Start background sync
note-daemon --stop                      # Stop daemon
note-daemon --restart                   # Restart (picks up config changes)
note-daemon --status                    # Show daemon status
note-daemon --start --interval 5        # Start with custom interval (5 minutes)
note-daemon -?                          # Show daemon help
```

## Output Examples

### Today's Notes with Sync Warnings
```
# Today (Friday 2025-08-23)

09:45 — We need to add Timur to standups
09:50 — Standups should be extended 10 minutes is not enough
16:20 — Multi-line meeting notes:
         - Discussed Q4 roadmap
         - Need to hire 2 frontend developers
         - Design system review next week

⚠️  Telegram sync stale (last: 14:30)
```

### Week View
```
# Current Week 25-08-18 — 25-08-24

## Monday 08-18
09:45 — We need to add Timur to standups
09:50 — Standups should be extended 10 minutes is not enough

## Tuesday 08-19
— no notes

## Wednesday 08-20
16:20 — I should ask for raise

## Thursday 08-21
— no notes

## Friday 08-22
— no notes

## Saturday 08-23
— no notes

## Sunday 08-24
— no notes
```

### Sync Status
```
✓ All sync providers healthy

# Or when there are issues:
Sync Status:

  ⚠️  Telegram sync stale (last: 14:30)
  🗑️  Telegram has 3 old messages (>48h)
```

## Configuration

### Main Configuration (`~/.note-app-files/notes-config.json`)
```json
{
  "storage": {
    "type": "json",
    "file_path": "~/.note-app-files/notes.json"
  },
  "sync_providers": {
    "telegram": {
      "enabled": true,
      "bot_token": "your_bot_token_here",
      "allowed_user_id": 123456789,
      "sync_interval_minutes": 10,
      "sync_staleness_multiplier": 1.5
    }
  }
}
```

### File Organization
All app files are stored in `~/.note-app-files/` directory:
- **`notes-config.json`**: Main configuration (edit manually)
- **`notes-sync-state.json`**: Sync state tracking (managed by app)
- **`notes-daemon-state.json`**: Daemon state (managed by daemon)
- **`notes.json`**: Your actual notes data

## Data Storage

Notes are stored in JSON format with extensible schema:

```json
[
  {
    "id": 1,
    "timestamp": "2025-08-23T09:45:00.123456",
    "content": "We need to add Timur to standups",
    "type": "note",
    "meeting_id": null,
    "context": {},
    "tags": [],
    "todo_id": null
  },
  {
    "id": 2,
    "timestamp": "2025-08-23T16:20:15.654321",
    "content": "Meeting notes from Telegram",
    "type": "telegram",
    "meeting_id": null,
    "context": {},
    "tags": [],
    "todo_id": null
  }
]
```

## Advanced Usage

### Backup & Restore
```bash
# Backup all data
tar -czf ~/note-app-backup-$(date +%Y%m%d).tar.gz ~/.note-app-files/

# Restore
cd ~
tar -xzf ~/note-app-backup-20250823.tar.gz
```

### Integration with Other Tools
```bash
# Count TODO items in today's notes
note today | grep -c "TODO"

# Export notes containing specific keywords
note search "standup" | tee standup-notes.txt

# Monitor sync status in scripts
note status | grep -q "healthy" && echo "Sync OK" || echo "Sync Issues"
```

### Custom Sync Intervals
```bash
# Different intervals for different scenarios
note-daemon --start --interval 5     # Frequent sync (5 minutes)
note-daemon --start --interval 30    # Battery saving (30 minutes)
```

## Warning System

The app proactively warns about sync issues:

1. **Sync Staleness**: When sync is overdue based on configured interval
2. **Configuration Issues**: Missing tokens, invalid settings
3. **Old Messages**: Telegram messages that couldn't be deleted (>48h)
4. **Unauthorized Access**: Messages from unauthorized users
5. **Connection Failures**: Network or API errors

Warnings appear on **every** command to ensure you're aware of issues.

## Command Reference

### Core Commands
| Command | Description | Example |
|---------|-------------|---------|
| `note "text"` | Add note (shorthand) | `note "Quick thought"` |
| `note add "text"` | Add note (explicit) | `note add "Multi-line note"` |
| `note list` | Show recent notes | `note list` |
| `note today` | Show today's notes | `note today` |
| `note today~N` | Show notes N days ago | `note today~3` |
| `note week` | Show current week | `note week` |
| `note week~N` | Show week N weeks ago | `note week~1` |
| `note search "text"` | Search notes | `note search "meeting"` |
| `note filter --date DATE` | Show specific date | `note filter --date 2025-08-23` |

### Sync Commands (NEW)
| Command | Description | Example |
|---------|-------------|---------|
| `note sync` | Sync all providers | `note sync` |
| `note sync --provider NAME` | Sync specific provider | `note sync --provider telegram` |
| `note status` | Show sync status | `note status` |

### Daemon Commands (NEW)
| Command | Description | Example |
|---------|-------------|---------|
| `note-daemon --start` | Start daemon | `note-daemon --start` |
| `note-daemon --stop` | Stop daemon | `note-daemon --stop` |
| `note-daemon --restart` | Restart daemon | `note-daemon --restart` |
| `note-daemon --status` | Show daemon status | `note-daemon --status` |
| `note-daemon --start --interval N` | Start with custom interval | `note-daemon --start --interval 5` |

## Requirements

- **Python 3.6+** (uses f-strings and pathlib)
- **No external dependencies** for core functionality
- **Internet connection** for Telegram sync (optional)

## Extensibility

The modular architecture makes it easy to add new features:

### Adding New Sync Providers
1. Implement the `SyncProvider` interface in `sync/your_provider.py`
2. Register the provider in `main.py`
3. Add configuration section
4. Zero changes to core business logic required

### Adding New Storage Backends  
1. Implement the `StorageBackend` interface in `storage/your_storage.py`
2. Update configuration to specify new storage type
3. Zero changes to business logic required

### Example: WhatsApp Integration
The architecture is ready for WhatsApp, Slack, Discord, or any other messaging platform integration.

## Troubleshooting

### Installation Issues
```bash
# Permission denied
chmod +x note.py note-daemon.py

# Command not found
which note                              # Check if symlink exists
ls -la /usr/local/bin/note             # Verify symlink
```

### Telegram Issues
```bash
# Test bot configuration
note sync --provider telegram          # Try manual sync

# Check bot token
curl -s "https://api.telegram.org/bot<TOKEN>/getMe"

# Check configuration
cat ~/.note-app-files/notes-config.json | jq '.sync_providers.telegram'
```

### Daemon Issues
```bash
# Check daemon status
note-daemon --status

# View daemon logs (if running in foreground)
note-daemon --start                     # Will show sync logs

# Restart daemon to pick up config changes
note-daemon --restart
```

### Sync Issues
```bash
# Check sync warnings
note status

# Manual sync to debug
note sync

# Check sync state
cat ~/.note-app-files/notes-sync-state.json | jq
```

## Roadmap

### ✅ Completed (v2.0)
- Modular architecture
- Telegram bot integration  
- Background sync daemon
- Configuration system
- Warning system

### 🚀 Planned Features
- **WhatsApp Integration**: Send notes via WhatsApp
- **Calendar Integration**: Auto-associate notes with calendar events
- **Todo Integration**: Convert notes to todo items
- **AI Analysis**: Auto-categorization and tag suggestion
- **Export Options**: Markdown, CSV, PDF export
- **Project Context**: Separate note spaces for different projects
- **Cloud Storage**: Google Drive, Dropbox, iCloud sync
- **Mobile App**: Companion mobile app
- **Web Interface**: Browser-based note management

### 🔧 Possible Integrations
- Slack/Discord/Teams bots
- Google Calendar / Outlook calendar
- Todoist, Things, or other todo apps
- Git integration for project-specific notes
- IFTTT/Zapier webhooks
- Voice-to-text via speech recognition

## Contributing

This tool follows clean architecture principles:

1. **Keep it fast** - Note addition should be instant
2. **Maintain backwards compatibility** - Don't break existing workflows
3. **Preserve simplicity** - Complex features should be optional
4. **Follow patterns** - Use existing interfaces for new features
5. **Test thoroughly** - Edge cases in date parsing, sync, multi-line handling

### Development Setup
```bash
git clone https://github.com/yourrepo/note-manager.git
cd note-manager
python3 -m note_manager.main -?         # Test core functionality
python3 note-daemon.py --status         # Test daemon
```

## License

MIT License - Use it however you want, just don't blame me if your notes disappear 😉

---

**Happy note-taking! 📝🚀**

*Now with superpowers via Telegram integration and background sync!*