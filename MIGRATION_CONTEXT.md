# Note Manager - Migration Context

## Project Overview
Console-based note manager with Telegram sync and time tracking functionality.

## Current State

### Core Features
1. **Note Management**: CLI for creating, searching, and reviewing notes
2. **Telegram Sync**: Background daemon syncs notes from Telegram bot
3. **Time Tracking**: Activity tracking with `$track` commands in notes
4. **Plugin System**: Command-based plugins for extensible functionality

### Recent Work Completed

#### Time Tracking System
- **Plugin Architecture**: Time tracking integrated as a plugin with `$track` command
- **Smart Duration Calculation**: Calculates activity duration based on timestamps between consecutive notes
- **Tracking Window**: 08:00 AM - 00:00 (midnight) enforced
- **Reporting**: Daily, weekly, monthly reports sorted by duration (descending)
- **CSV Export**: Export activity data for external analysis
- **Logs**: Date-based logs with automatic cleanup (1 day retention)

#### Sync System Fixes
- **Fixed**: Telegram sync was creating Note objects prematurely, causing command extraction to fail
- **Solution**: Introduced `RawMessage` dataclass - sync providers return raw data, only `note_manager` creates Note objects
- **Result**: `$track` commands from Telegram now work correctly

#### Known Issues & Current Bugs

**CRITICAL - Tracking Window Logic Has Bugs**:
The file `/note_manager/services/time_tracking_service.py` has issues with tracking window handling:
- Activities at midnight (00:00) sometimes get counted incorrectly
- Duration calculation across day boundaries may be wrong
- User is currently fixing these issues manually

The problematic logic is in `track_activities()` method around lines 21-36.

### Architecture

```
note_manager/
├── cli/                    # CLI interfaces
│   ├── note_cli.py
│   ├── daemon_cli.py
│   └── time_tracking_cli.py
├── commands/               # Command pattern implementation
├── config/                 # Configuration managers
├── core/                   # Core business logic
│   ├── note_manager.py
│   └── sync_manager.py
├── daemon/                 # Background sync daemon
├── di/                     # Dependency injection
├── models/                 # Data models
│   ├── note.py            # Note model with command extraction
│   └── time_entry.py      # Time tracking models
├── plugins/               # Plugin system
│   ├── command_system.py  # Plugin manager and base classes
│   └── time_plugin.py     # Time tracking plugin
├── services/              # Business logic services
│   └── time_tracking_service.py  # ⚠️ HAS BUGS - being fixed
├── storage/               # Storage backends
│   ├── json_storage.py
│   └── sqlite_time_storage.py
└── sync/                  # Sync providers
    ├── base.py            # SyncResult with RawMessage
    └── telegram_sync.py   # Telegram integration

config-examples/           # Sample configuration files
├── notes-config.json
└── time_tracking.json
```

### Data Flow

#### Note Creation (CLI)
```
User: note "content $track activity"
  ↓
main.py → NoteCLI → NoteManager.add_note()
  ↓
Note.__init__() → extracts commands (stores in _pending_commands)
  ↓
Note.execute_commands() → PluginManager.get_instance() → TimeTrackingPlugin.execute()
  ↓
TimeTrackingService.track_activities() → creates TimeEntry
  ↓
SqliteTimeStorage.add_entries() → saves to time_tracking.db
```

#### Note Creation (Telegram Sync)
```
Telegram Bot receives message
  ↓
Daemon: SyncDaemon → SyncManager.sync_provider("telegram")
  ↓
TelegramSyncProvider.sync_incoming() → returns RawMessage objects
  ↓
SyncManager → NoteManager.add_note(raw_message.content, timestamp=raw_message.timestamp)
  ↓
(same flow as CLI from here)
```

### Configuration Files

**User Config Directory**: `~/.note-app-files/`

Files:
- `notes-config.json` - Main app config (Telegram bot token, etc.)
- `notes-sync-state.json` - Sync state tracking
- `notes-daemon-state.json` - Daemon state
- `time_tracking.json` - Time tracking config
- `time_tracking.db` - SQLite database for time entries
- `notes.json` - Note storage
- `telegram_sync_YYYY-MM-DD.log` - Daily sync logs
- `sync_manager_YYYY-MM-DD.log` - Daily sync manager logs

**Sample Configs**: `/config-examples/`

### Installation & Setup on New Computer

#### 1. Prerequisites
```bash
# Python 3.6+
python3 --version

# Git (to clone the repo)
git --version
```

#### 2. Clone Repository
```bash
cd ~/projects  # or wherever you want
git clone <repo-url> note
cd note
```

#### 3. Install Application
```bash
# Install the package in development mode
pip3 install -e .

# Verify installation
note -?
note-daemon -?
```

#### 4. Configuration Setup

**Copy config files from old computer**:
```bash
# On OLD computer - create backup
cd ~/.note-app-files
tar -czf ~/note-app-files-backup.tar.gz .

# Transfer the tar.gz to new computer

# On NEW computer - restore
mkdir -p ~/.note-app-files
cd ~/.note-app-files
tar -xzf ~/note-app-files-backup.tar.gz
```

**Or create fresh configs**:
```bash
mkdir -p ~/.note-app-files

# Copy sample configs
cp config-examples/notes-config.json ~/.note-app-files/
cp config-examples/time_tracking.json ~/.note-app-files/

# Edit with your Telegram bot token and user ID
nano ~/.note-app-files/notes-config.json
```

#### 5. Start Daemon
```bash
# Start background sync daemon
note-daemon --start

# Check status
note-daemon --status
```

### Key Commands

#### Notes
```bash
note "your note content"                    # Add note
note "meeting notes $track meeting"         # Add note with time tracking
note today                                  # Show today's notes
note week                                   # Show this week's notes
note search "query"                         # Search notes
note sync                                   # Manual sync from Telegram
```

#### Time Tracking
```bash
note track "activity"                       # Track activity
note track "meeting, planning"              # Track multiple activities
note track today                            # Today's report
note track today~1                          # Yesterday's report
note track week                             # This week's report
note track month                            # This month's report
note track export csv                       # Export to CSV
```

#### Daemon
```bash
note-daemon --start                         # Start daemon
note-daemon --stop                          # Stop daemon
note-daemon --restart                       # Restart daemon
note-daemon --status                        # Show status
```

### Important Implementation Details

#### Plugin System Singleton
- `PluginManager` uses singleton pattern via `get_instance()`
- Must call `container.get(PluginManager)` in both `main.py` and daemon to initialize
- This ensures plugins are registered before Note objects try to use them

#### Time Tracking Window
- Default: 08:00 - 00:00 (midnight)
- Activities outside this window are clipped/rejected
- **Current Issue**: Logic for handling midnight entries and day boundaries has bugs
- Located in: `time_tracking_service.py` - `track_activities()` method

#### Sync Provider Architecture
- Providers return `RawMessage` (not `Note` objects)
- Only `NoteManager.add_note()` creates Note objects
- This ensures command extraction happens at the right time

#### Logging
- Date-based log files: `telegram_sync_YYYY-MM-DD.log`
- Automatic cleanup: logs older than 1 day are deleted
- Cleanup happens on provider initialization (each sync)

### Testing Notes

**DO NOT TEST ON PRODUCTION DATABASE**
- Production data: `~/.note-app-files/time_tracking.db`
- For testing, use mock data or temporary test databases
- Never query/modify production DB for debugging

### Dependencies

No external dependencies for core functionality. Standard library only:
- `json` - Configuration and storage
- `sqlite3` - Time tracking database
- `urllib` - HTTP requests for Telegram API
- `datetime`, `pathlib`, `argparse`, etc.

### Telegram Bot Setup

If setting up fresh:
1. Create bot via @BotFather on Telegram
2. Get bot token
3. Get your user ID (send message to @userinfobot)
4. Add to `notes-config.json`:
```json
{
  "sync_providers": {
    "telegram": {
      "enabled": true,
      "bot_token": "YOUR_BOT_TOKEN",
      "allowed_user_id": YOUR_USER_ID,
      "sync_interval_minutes": 1
    }
  }
}
```

### Recent Database Cleanup Operations

Activity name consolidations performed:
- Meal activities → "трапезничал"
- Meeting activities → "sync"
- Personal calls → "личный звонок"
- Planning activities → "планирование"

### Next Steps on New Computer

1. Install and configure as described above
2. Test basic note creation: `note "test"`
3. Test time tracking: `note track "test activity"`
4. Test Telegram sync: Send message to bot, run `note sync`
5. **Fix time tracking window bugs** in `time_tracking_service.py`
6. Run `note track today` to verify tracking works correctly

### Critical Files to Review/Fix

1. **`/note_manager/services/time_tracking_service.py`** - Has tracking window bugs
2. **`/note_manager/models/time_entry.py`** - TimeWindow validation logic
3. **`/note_manager/plugins/command_system.py`** - Plugin manager singleton
4. **`/note_manager/sync/telegram_sync.py`** - Telegram integration with logging

### Contact & Support

- GitHub issues: (if applicable)
- Project README: `/README.md`
- Workflow guide: `/WORKFLOW.md`

---

**Last Updated**: 2025-10-03
**Migration Context Version**: 1.0
