#!/usr/bin/env python3
"""
Console Note Manager
A simple, extensible note-taking tool for busy managers.

Usage:
    note "Quick note here"
    note add "Multi-line note
    with proper formatting"
    note today
    note today~3
    note week
    note week~1
    note search "keyword"
    note -?
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

class NoteManager:
    def __init__(self, notes_file=None):
        # Store notes in ~/.notes.json
        if notes_file is None:
            home = Path.home()
            self.notes_file = home / ".notes.json"
        else:
            self.notes_file = Path(notes_file)
        
        self.notes = self._load_notes()
    
    def _load_notes(self):
        """Load notes from JSON file"""
        if self.notes_file.exists():
            try:
                with open(self.notes_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load notes from {self.notes_file}: {e}")
                return []
        return []
    
    def _save_notes(self):
        """Save notes to JSON file"""
        try:
            # Create directory if it doesn't exist
            self.notes_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.notes_file, 'w', encoding='utf-8') as f:
                json.dump(self.notes, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving notes: {e}")
            sys.exit(1)
    
    def _get_next_id(self):
        """Get next available note ID"""
        if not self.notes:
            return 1
        return max(note['id'] for note in self.notes) + 1
    
    def add_note(self, content):
        """Add a new note with timestamp"""
        note = {
            'id': self._get_next_id(),
            'timestamp': datetime.now().isoformat(),
            'content': content.strip(),
            'type': 'note',
            'meeting_id': None,
            'context': {},
            'tags': [],
            'todo_id': None
        }
        
        self.notes.append(note)
        self._save_notes()
        
        # Pretty print confirmation
        dt = datetime.fromisoformat(note['timestamp'])
        print(f"✓ Note added [{dt.strftime('%H:%M')}]: {content}")
        return note['id']
    
    def list_notes(self, limit=20):
        """List recent notes"""
        if not self.notes:
            print("No notes found.")
            return
        
        sorted_notes = sorted(self.notes, key=lambda x: x['timestamp'], reverse=True)
        notes_to_show = sorted_notes[:limit] if limit else sorted_notes
        
        print(f"Last {len(notes_to_show)} notes:\n")
        for note in notes_to_show:
            dt = datetime.fromisoformat(note['timestamp'])
            content_lines = note['content'].split('\n')
            first_line = content_lines[0]
            
            print(f"[{dt.strftime('%m-%d %H:%M')}] {first_line}")
            # Show additional lines with proper indentation
            for line in content_lines[1:]:
                print(f"                {line}")
    
    def search_notes(self, query):
        """Search notes by content"""
        query_lower = query.lower()
        found = []
        
        for note in self.notes:
            if query_lower in note['content'].lower():
                found.append(note)
        
        if not found:
            print(f"No notes found containing: '{query}'")
            return
        
        print(f"Found {len(found)} note(s) containing '{query}':\n")
        for note in sorted(found, key=lambda x: x['timestamp'], reverse=True):
            dt = datetime.fromisoformat(note['timestamp'])
            content_lines = note['content'].split('\n')
            first_line = content_lines[0]
            
            print(f"[{dt.strftime('%m-%d %H:%M')}] {first_line}")
            for line in content_lines[1:]:
                print(f"                {line}")
    
    def get_notes_for_date(self, target_date):
        """Get notes for a specific date"""
        notes_for_date = []
        
        for note in self.notes:
            note_date = datetime.fromisoformat(note['timestamp']).date()
            if note_date == target_date:
                notes_for_date.append(note)
        
        return sorted(notes_for_date, key=lambda x: x['timestamp'])
    
    def show_today(self, days_ago=0):
        """Show notes for today or N days ago"""
        target_date = (datetime.now() - timedelta(days=days_ago)).date()
        notes = self.get_notes_for_date(target_date)
        
        date_str = target_date.strftime('%Y-%m-%d')
        day_name = target_date.strftime('%A')
        
        if days_ago == 0:
            print(f"# Today ({day_name} {date_str})\n")
        elif days_ago == 1:
            print(f"# Yesterday ({day_name} {date_str})\n")
        else:
            print(f"# {days_ago} days ago ({day_name} {date_str})\n")
        
        if not notes:
            print("— no notes")
        else:
            for note in notes:
                dt = datetime.fromisoformat(note['timestamp'])
                content_lines = note['content'].split('\n')
                first_line = content_lines[0]
                
                print(f"{dt.strftime('%H:%M')} — {first_line}")
                for line in content_lines[1:]:
                    print(f"         {line}")
    
    def show_week(self, weeks_ago=0):
        """Show notes for current week or N weeks ago, grouped by day"""
        today = datetime.now()
        
        # Calculate start of target week (Monday)
        days_since_monday = today.weekday()
        start_of_current_week = today - timedelta(days=days_since_monday)
        start_of_target_week = start_of_current_week - timedelta(weeks=weeks_ago)
        
        # Generate all days of the week
        week_days = []
        for i in range(7):
            day = start_of_target_week + timedelta(days=i)
            week_days.append(day)
        
        # Format week header
        start_date = week_days[0].strftime('%y-%m-%d')
        end_date = week_days[6].strftime('%y-%m-%d')
        
        if weeks_ago == 0:
            print(f"# Current Week {start_date} — {end_date}\n")
        elif weeks_ago == 1:
            print(f"# Last Week {start_date} — {end_date}\n")
        else:
            print(f"# Week {weeks_ago} weeks ago {start_date} — {end_date}\n")
        
        # Show each day
        for day in week_days:
            day_name = day.strftime('%A')
            day_date = day.strftime('%m-%d')
            notes = self.get_notes_for_date(day.date())
            
            print(f"## {day_name} {day_date}")
            
            if not notes:
                print("— no notes")
            else:
                for note in notes:
                    dt = datetime.fromisoformat(note['timestamp'])
                    content_lines = note['content'].split('\n')
                    first_line = content_lines[0]
                    
                    print(f"{dt.strftime('%H:%M')} — {first_line}")
                    for line in content_lines[1:]:
                        print(f"         {line}")
            
            print()  # Empty line after each day
    
    def filter_by_date(self, date_str):
        """Filter notes by specific date"""
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            print(f"Invalid date format: {date_str}. Use YYYY-MM-DD")
            return
        
        notes = self.get_notes_for_date(target_date)
        day_name = target_date.strftime('%A')
        
        print(f"# Notes for {day_name} {date_str}\n")
        
        if not notes:
            print("— no notes")
        else:
            for note in notes:
                dt = datetime.fromisoformat(note['timestamp'])
                content_lines = note['content'].split('\n')
                first_line = content_lines[0]
                
                print(f"{dt.strftime('%H:%M')} — {first_line}")
                for line in content_lines[1:]:
                    print(f"         {line}")

def parse_time_modifier(time_arg):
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

def show_help():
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

def main():
    if len(sys.argv) == 1:
        show_help()
        return
    
    # Handle help flag
    if sys.argv[1] == '-?':
        show_help()
        return
    
    # Initialize note manager
    nm = NoteManager()
    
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
            nm.add_note(sys.argv[1])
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
            nm.add_note(args.content)
        else:
            print("Please provide note content")
    
    elif args.command == 'list':
        nm.list_notes()
    
    elif args.command and args.command.startswith('today'):
        base, offset = parse_time_modifier(args.command)
        nm.show_today(offset)
    
    elif args.command and args.command.startswith('week'):
        base, offset = parse_time_modifier(args.command)
        nm.show_week(offset)
    
    elif args.command == 'search':
        if args.content:
            nm.search_notes(args.content)
        else:
            print("Please provide search query")
    
    elif args.command == 'filter':
        if args.date:
            nm.filter_by_date(args.date)
        else:
            print("Please provide --date argument")
    
    else:
        print(f"Unknown command: {args.command}")
        show_help()

if __name__ == '__main__':
    main()