# Console Note Manager

A simple, fast console-based note-taking tool designed for busy managers and developers who need to capture thoughts quickly and find them easily later.

## Features

- **Lightning Fast**: Add notes in seconds from your terminal
- **Smart Time Navigation**: View notes by day, week, or time offsets
- **Multi-line Support**: Capture detailed notes with proper formatting
- **Powerful Search**: Find notes by content or date
- **Week View**: See your notes organized by day with empty days shown
- **Extensible**: JSON storage format ready for future integrations

## Installation

1. **Download the script**:
   ```bash
   curl -o note.py https://raw.githubusercontent.com/yourrepo/note-manager/main/note.py
   chmod +x note.py
   ```

2. **Make it globally accessible** (optional but recommended):
   ```bash
   # Option 1: Symlink to your PATH
   sudo ln -s $(pwd)/note.py /usr/local/bin/note
   
   # Option 2: Copy to your PATH
   sudo cp note.py /usr/local/bin/note
   
   # Option 3: Add alias to your shell config
   echo 'alias note="python3 /path/to/note.py"' >> ~/.bashrc
   ```

3. **Verify installation**:
   ```bash
   note -?
   ```

## Quick Start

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

## Usage

### Adding Notes

```bash
# Quick single-line note
note "Your note here"

# Multi-line note with formatting
note add "Project status update:
✅ Authentication module completed
🔄 Payment integration in progress  
⏳ UI redesign pending approval"

# Both commands support multi-line input
note "Line 1
Line 2
Line 3"
```

### Viewing Notes

```bash
# Recent notes (last 20)
note list

# Today's notes
note today

# Yesterday's notes  
note today~1

# Notes from 3 days ago
note today~3

# Current week (Monday-Sunday)
note week

# Last week
note week~1

# 2 weeks ago
note week~2
```

### Searching Notes

```bash
# Search by content
note search "meeting"
note search "standup"

# Filter by specific date
note filter --date 2025-08-23
```

### Getting Help

```bash
note -?
```

## Output Examples

### Today's Notes
```
# Today (Friday 2025-08-23)

09:45 — We need to add Timur to standups
09:50 — Standups should be extended 10 minutes is not enough
16:20 — Multi-line meeting notes:
         - Discussed Q4 roadmap
         - Need to hire 2 frontend developers
         - Design system review next week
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

## Data Storage

Notes are stored in `~/.notes.json` in a simple, readable format:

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
  }
]
```

## Advanced Usage

### Backup Your Notes
```bash
# Backup
cp ~/.notes.json ~/notes-backup-$(date +%Y%m%d).json

# Restore
cp ~/notes-backup-20250823.json ~/.notes.json
```

### Search in Raw JSON
```bash
# Use jq for complex queries
cat ~/.notes.json | jq '.[] | select(.content | contains("meeting"))'

# Grep for quick searches
grep -i "keyword" ~/.notes.json
```

### Integration with Other Tools
```bash
# Pipe today's notes to other commands
note today | grep -E "TODO|FIXME" | wc -l

# Export notes for a date range
# (Custom script needed - see Roadmap)
```

## Command Reference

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
| `note -?` | Show help | `note -?` |

## Requirements

- Python 3.6+ (uses f-strings and pathlib)
- No external dependencies required

## Roadmap

### Planned Features
- **Calendar Integration**: Auto-associate notes with calendar events
- **Todo Integration**: `note --todo "task"` creates todo items
- **AI Analysis**: Auto-categorization and tag suggestion
- **Export Options**: Markdown, CSV, PDF export
- **Project Context**: Separate note spaces for different projects
- **Sync Support**: Cloud backup and sync across devices

### Possible Integrations
- Google Calendar / Outlook calendar events
- Todoist, Things, or other todo apps
- Slack/Teams for sharing meeting notes
- Git integration for project-specific notes

## Contributing

This tool is designed to be simple and focused. When contributing:

1. **Keep it fast** - Note addition should be instant
2. **Maintain backwards compatibility** - Don't break existing JSON format
3. **Preserve simplicity** - Complex features should be optional
4. **Test thoroughly** - Edge cases in date parsing, multi-line handling

## License

MIT License - Use it however you want, just don't blame me if your notes disappear 😉

## Troubleshooting

### Common Issues

**"Permission denied" when running note**
```bash
chmod +x note.py
```

**Command not found**
```bash
# Check if the symlink/alias is set up correctly
which note
```

**Notes not saving**
```bash
# Check permissions on home directory
ls -la ~/.notes.json
```

**Multi-line notes not working**
Make sure to use quotes around your multi-line text:
```bash
# ✅ Correct
note "Line 1
Line 2"

# ❌ Incorrect  
note Line 1
Line 2
```

---

**Happy note-taking! 📝**