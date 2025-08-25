# Configuration Examples

This directory contains example configuration files for the Note Manager application.

## Setup Instructions

### After Installation
If you ran `./install.sh`, the basic config is already set up. You just need to configure Telegram (optional):

1. **Edit the configuration**:
   ```bash
   # Config was copied during installation, just edit it
   nano ~/.note-app-files/notes-config.json
   ```
   - Set `enabled: true` for Telegram if you want to use it
   - Add your `bot_token` from [@BotFather](https://t.me/botfather)
   - Add your `allowed_user_id` from [@userinfobot](https://t.me/userinfobot)

### Manual Setup
If you didn't use the installer:

1. **Copy the main config to your app directory**:
   ```bash
   mkdir -p ~/.note-app-files
   cp config-examples/notes-config.json ~/.note-app-files/notes-config.json
   ```

2. **Edit the configuration** (same as above)

3. **Example with Telegram enabled**:
   ```json
   {
     "storage": {
       "type": "json",
       "file_path": "~/.note-app-files/notes.json"
     },
     "sync_providers": {
       "telegram": {
         "enabled": true,
         "bot_token": "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz",
         "allowed_user_id": 123456789,
         "sync_interval_minutes": 10,
         "sync_staleness_multiplier": 1.5
       }
     }
   }
   ```

## File Organization

All app files are stored in `~/.note-app-files/` directory:

- **`notes-config.json`**: Main configuration (copy from examples)
- **`notes-sync-state.json`**: Sync state tracking (auto-created by app)  
- **`notes-daemon-state.json`**: Daemon state (auto-created by daemon)
- **`notes.json`**: Your actual notes data (auto-created)

## Getting Started

### After Running ./install.sh

1. **Test basic functionality**:
   ```bash
   note "my first note"
   note today
   ```

2. **For Telegram integration**:
   - Edit `~/.note-app-files/notes-config.json` with your bot credentials
   - Start daemon: `note-daemon --start`
   - Check status: `note status`

### Manual Setup

1. **Setup configuration**:
   ```bash
   mkdir -p ~/.note-app-files
   cp config-examples/notes-config.json ~/.note-app-files/notes-config.json
   ```

2. **Make scripts executable and test**:
   ```bash
   chmod +x note.py note-daemon.py
   ./note.py "my first note"
   ```

3. **For global commands**:
   ```bash
   sudo ln -sf $(pwd)/note.py /usr/local/bin/note
   sudo ln -sf $(pwd)/note-daemon.py /usr/local/bin/note-daemon
   ```

## Directory Structure

```
~/.note-app-files/
├── notes-config.json      # Main configuration
├── notes-sync-state.json  # Sync tracking (auto-created)
├── notes-daemon-state.json # Daemon state (auto-created)  
└── notes.json            # Your notes (auto-created)
```

The app automatically creates the `~/.note-app-files` directory and manages all files within it. You only need to copy and edit the main configuration file.