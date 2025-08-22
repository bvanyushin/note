#!/usr/bin/env python3
"""
Console Note Manager - Refactored Architecture
A simple, extensible note-taking tool with pluggable storage backends.
"""

import argparse
import json
import sys
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

# Data Models
class Note:
    """Note data model"""
    def __init__(self, id: int, timestamp: str, content: str, 
                 note_type: str = "note", meeting_id: Optional[str] = None,
                 context: Optional[Dict] = None, tags: Optional[List[str]] = None,
                 todo_id: Optional[str] = None):
        self.id = id
        self.timestamp = timestamp
        self.content = content.strip()
        self.type = note_type
        self.meeting_id = meeting_id
        self.context = context or {}
        self.tags = tags or []
        self.todo_id = todo_id
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert note to dictionary"""
        return {
            'id': self.id,
            'timestamp': self.timestamp,
            'content': self.content,
            'type': self.type,
            'meeting_id': self.meeting_id,
            'context': self.context,
            'tags': self.tags,
            'todo_id': self.todo_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Note':
        """Create note from dictionary"""
        return cls(
            id=data['id'],
            timestamp=data['timestamp'],
            content=data['content'],
            note_type=data.get('type', 'note'),
            meeting_id=data.get('meeting_id'),
            context=data.get('context', {}),
            tags=data.get('tags', []),
            todo_id=data.get('todo_id')
        )
    
    def get_datetime(self) -> datetime:
        """Get datetime object from timestamp"""
        return datetime.fromisoformat(self.timestamp)

# Storage Interface
class StorageBackend(ABC):
    """Abstract storage backend interface"""
    
    @abstractmethod
    def load_notes(self) -> List[Note]:
        """Load all notes from storage"""
        pass
    
    @abstractmethod
    def save_notes(self, notes: List[Note]) -> None:
        """Save notes to storage"""
        pass
    
    @abstractmethod
    def get_next_id(self, notes: List[Note]) -> int:
        """Get next available note ID"""
        pass

# JSON Storage Implementation
class JsonStorageBackend(StorageBackend):
    """JSON file storage backend"""
    
    def __init__(self, file_path: Optional[str] = None):
        if file_path is None:
            self.file_path = Path.home() / ".notes.json"
        else:
            self.file_path = Path(file_path)
    
    def load_notes(self) -> List[Note]:
        """Load notes from JSON file"""
        if not self.file_path.exists():
            return []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [Note.from_dict(note_data) for note_data in data]
        except (json.JSONDecodeError, IOError, KeyError) as e:
            print(f"Warning: Could not load notes from {self.file_path}: {e}")
            return []
    
    def save_notes(self, notes: List[Note]) -> None:
        """Save notes to JSON file"""
        try:
            # Create directory if it doesn't exist
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert notes to dictionaries
            data = [note.to_dict() for note in notes]
            
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving notes: {e}")
            sys.exit(1)
    
    def get_next_id(self, notes: List[Note]) -> int:
        """Get next available note ID"""
        if not notes:
            return 1
        return max(note.id for note in notes) + 1

# Future storage backends can be easily added:
#
# class DatabaseStorageBackend(StorageBackend):
#     def __init__(self, db_path: str):
#         self.db_path = db_path
#     
#     def load_notes(self) -> List[Note]:
#         # SQLite implementation
#         pass
#
# class CloudStorageBackend(StorageBackend):
#     def __init__(self, api_key: str):
#         self.api_key = api_key
#     
#     def load_notes(self) -> List[Note]:
#         # Cloud API implementation
#         pass

# Core Business Logic
class NoteManager:
    """Core note management logic, storage-agnostic"""
    
    def __init__(self, storage_backend: StorageBackend):
        self.storage = storage_backend
        self.notes = self.storage.load_notes()
    
    def add_note(self, content: str, note_type: str = "note") -> int:
        """Add a new note"""
        note = Note(
            id=self.storage.get_next_id(self.notes),
            timestamp=datetime.now().isoformat(),
            content=content,
            note_type=note_type
        )
        
        self.notes.append(note)
        self.storage.save_notes(self.notes)
        
        return note.id
    
    def get_recent_notes(self, limit: int = 20) -> List[Note]:
        """Get recent notes sorted by timestamp"""
        return sorted(self.notes, key=lambda x: x.timestamp, reverse=True)[:limit]
    
    def search_notes(self, query: str) -> List[Note]:
        """Search notes by content"""
        query_lower = query.lower()
        found = [note for note in self.notes if query_lower in note.content.lower()]
        return sorted(found, key=lambda x: x.timestamp, reverse=True)
    
    def get_notes_for_date(self, target_date) -> List[Note]:
        """Get notes for a specific date"""
        notes_for_date = []
        
        for note in self.notes:
            note_date = note.get_datetime().date()
            if note_date == target_date:
                notes_for_date.append(note)
        
        return sorted(notes_for_date, key=lambda x: x.timestamp)
    
    def get_notes_for_date_range(self, start_date, end_date) -> List[Note]:
        """Get notes for a date range"""
        notes_in_range = []
        
        for note in self.notes:
            note_date = note.get_datetime().date()
            if start_date <= note_date <= end_date:
                notes_in_range.append(note)
        
        return sorted(notes_in_range, key=lambda x: x.timestamp)

# Output Formatting
class OutputFormatter:
    """Handles all output formatting"""
    
    @staticmethod
    def format_note_line(note: Note, show_date: bool = True) -> str:
        """Format a single note for display"""
        dt = note.get_datetime()
        content_lines = note.content.split('\n')
        first_line = content_lines[0]
        
        if show_date:
            time_str = dt.strftime('%m-%d %H:%M')
        else:
            time_str = dt.strftime('%H:%M')
        
        result = f"[{time_str}] {first_line}" if show_date else f"{time_str} — {first_line}"
        
        # Add additional lines with proper indentation
        indent = "                " if show_date else "         "
        for line in content_lines[1:]:
            result += f"\n{indent}{line}"
        
        return result
    
    @staticmethod
    def format_note_list(notes: List[Note], title: str) -> str:
        """Format a list of notes"""
        if not notes:
            return f"{title}\n\nNo notes found."
        
        result = f"{title}\n\n"
        for note in notes:
            result += OutputFormatter.format_note_line(note) + "\n"
        
        return result.rstrip()
    
    @staticmethod
    def format_today_notes(notes: List[Note], days_ago: int, target_date) -> str:
        """Format today/yesterday notes"""
        date_str = target_date.strftime('%Y-%m-%d')
        day_name = target_date.strftime('%A')
        
        if days_ago == 0:
            title = f"# Today ({day_name} {date_str})"
        elif days_ago == 1:
            title = f"# Yesterday ({day_name} {date_str})"
        else:
            title = f"# {days_ago} days ago ({day_name} {date_str})"
        
        if not notes:
            return f"{title}\n\n— no notes"
        
        result = f"{title}\n\n"
        for note in notes:
            result += OutputFormatter.format_note_line(note, show_date=False) + "\n"
        
        return result.rstrip()
    
    @staticmethod
    def format_week_notes(notes_by_day: Dict, start_date, end_date, weeks_ago: int) -> str:
        """Format week view with notes grouped by day"""
        start_str = start_date.strftime('%y-%m-%d')
        end_str = end_date.strftime('%y-%m-%d')
        
        if weeks_ago == 0:
            title = f"# Current Week {start_str} — {end_str}"
        elif weeks_ago == 1:
            title = f"# Last Week {start_str} — {end_str}"
        else:
            title = f"# Week {weeks_ago} weeks ago {start_str} — {end_str}"
        
        result = f"{title}\n\n"
        
        # Show each day
        current_day = start_date
        for i in range(7):
            day_name = current_day.strftime('%A')
            day_date = current_day.strftime('%m-%d')
            day_notes = notes_by_day.get(current_day.date(), [])
            
            result += f"## {day_name} {day_date}\n"
            
            if not day_notes:
                result += "— no notes\n"
            else:
                for note in day_notes:
                    result += OutputFormatter.format_note_line(note, show_date=False) + "\n"
            
            result += "\n"  # Empty line after each day
            current_day += timedelta(days=1)
        
        return result.rstrip()

# CLI Interface
class NoteCLI:
    """Command-line interface handler"""
    
    def __init__(self, note_manager: NoteManager):
        self.nm = note_manager
    
    def parse_time_modifier(self, time_arg: str) -> tuple:
        """Parse time arguments like 'today~3' or 'week~1'"""
        if '~' in time_arg:
            base, modifier = time_arg.split('~', 1)
            try:
                offset = int(modifier)
                return base, offset
            except ValueError:
                print(f"Invalid time modifier: {modifier}. Must be a number.")
                sys.exit(1)
        else:
            return time_arg, 0
    
    def show_help(self):
        """Show help message"""
        help_text = """
note - Simple console note manager

Usage:
  note "text"                      Add note (shorthand)
  note add "text"                  Add note (multi-line supported)
  note list                        Show recent notes
  note today                       Show today's notes
  note today~N                     Show notes from N days ago
  note week                        Show current week (grouped by day)
  note week~N                      Show week from N weeks ago
  note search "keyword"            Search notes by content
  note filter --date YYYY-MM-DD   Show notes for specific date
  note -?                          Show this help

Examples:
  note "Quick meeting note"
  note add "Multi-line note
  with proper formatting"
  note today~1                     # yesterday's notes
  note week~2                      # 2 weeks ago
  note search "standup"            # find notes containing "standup"

Notes are stored in ~/.notes.json
"""
        print(help_text.strip())
    
    def add_note(self, content: str):
        """Add note and show confirmation"""
        note_id = self.nm.add_note(content)
        dt = datetime.now()
        print(f"✓ Note added [{dt.strftime('%H:%M')}]: {content}")
    
    def list_notes(self):
        """List recent notes"""
        notes = self.nm.get_recent_notes()
        output = OutputFormatter.format_note_list(notes, f"Last {len(notes)} notes:")
        print(output)
    
    def show_today(self, days_ago: int = 0):
        """Show notes for today or N days ago"""
        target_date = (datetime.now() - timedelta(days=days_ago)).date()
        notes = self.nm.get_notes_for_date(target_date)
        output = OutputFormatter.format_today_notes(notes, days_ago, target_date)
        print(output)
    
    def show_week(self, weeks_ago: int = 0):
        """Show notes for current week or N weeks ago, grouped by day"""
        today = datetime.now()
        
        # Calculate start of target week (Monday)
        days_since_monday = today.weekday()
        start_of_current_week = today - timedelta(days=days_since_monday)
        start_of_target_week = start_of_current_week - timedelta(weeks=weeks_ago)
        end_of_target_week = start_of_target_week + timedelta(days=6)
        
        # Get notes for the week
        notes = self.nm.get_notes_for_date_range(
            start_of_target_week.date(), 
            end_of_target_week.date()
        )
        
        # Group notes by day
        notes_by_day = {}
        for note in notes:
            note_date = note.get_datetime().date()
            if note_date not in notes_by_day:
                notes_by_day[note_date] = []
            notes_by_day[note_date].append(note)
        
        output = OutputFormatter.format_week_notes(
            notes_by_day, 
            start_of_target_week, 
            end_of_target_week, 
            weeks_ago
        )
        print(output)
    
    def search_notes(self, query: str):
        """Search notes by content"""
        found = self.nm.search_notes(query)
        
        if not found:
            print(f"No notes found containing: '{query}'")
            return
        
        output = OutputFormatter.format_note_list(
            found, 
            f"Found {len(found)} note(s) containing '{query}':"
        )
        print(output)
    
    def filter_by_date(self, date_str: str):
        """Filter notes by specific date"""
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            print(f"Invalid date format: {date_str}. Use YYYY-MM-DD")
            return
        
        notes = self.nm.get_notes_for_date(target_date)
        day_name = target_date.strftime('%A')
        
        title = f"# Notes for {day_name} {date_str}"
        output = OutputFormatter.format_note_list(notes, title)
        print(output)

def main():
    if len(sys.argv) == 1:
        NoteCLI(None).show_help()
        return
    
    # Handle help flag
    if sys.argv[1] == '-?':
        NoteCLI(None).show_help()
        return
    
    # Initialize storage backend and note manager
    storage = JsonStorageBackend()  # Easy to swap: DatabaseStorageBackend(), etc.
    note_manager = NoteManager(storage)
    cli = NoteCLI(note_manager)
    
    # Handle direct note addition (shorthand)
    if len(sys.argv) == 2 and not sys.argv[1].startswith('-') and sys.argv[1] not in ['list', 'today', 'week']:
        # Check if it's a time command
        if sys.argv[1].startswith('today') or sys.argv[1].startswith('week'):
            pass  # Let it fall through to regular parsing
        elif sys.argv[1] in ['search']:
            print("Missing argument for search command")
            return
        else:
            # It's a direct note
            cli.add_note(sys.argv[1])
            return
    
    # Parse arguments
    parser = argparse.ArgumentParser(description='Simple console note manager', add_help=False)
    parser.add_argument('command', nargs='?', help='Command to execute')
    parser.add_argument('content', nargs='?', help='Note content')
    parser.add_argument('--date', help='Date filter (YYYY-MM-DD)')
    
    args, unknown = parser.parse_known_args()
    
    # Handle commands
    if args.command == 'add':
        if args.content:
            cli.add_note(args.content)
        else:
            print("Please provide note content")
    
    elif args.command == 'list':
        cli.list_notes()
    
    elif args.command and args.command.startswith('today'):
        base, offset = cli.parse_time_modifier(args.command)
        cli.show_today(offset)
    
    elif args.command and args.command.startswith('week'):
        base, offset = cli.parse_time_modifier(args.command)
        cli.show_week(offset)
    
    elif args.command == 'search':
        if args.content:
            cli.search_notes(args.content)
        else:
            print("Please provide search query")
    
    elif args.command == 'filter':
        if args.date:
            cli.filter_by_date(args.date)
        else:
            print("Please provide --date argument")
    
    else:
        print(f"Unknown command: {args.command}")
        cli.show_help()

if __name__ == '__main__':
    main()