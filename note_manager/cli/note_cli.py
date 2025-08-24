import argparse
import sys
from datetime import datetime, timedelta

from ..core.note_manager import NoteManager
from ..core.sync_manager import SyncManager
from ..formatting.output_formatter import OutputFormatter


class NoteCLI:
    """Command-line interface handler"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None):
        self.nm = note_manager
        self.sm = sync_manager
    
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
  note sync                        Sync all enabled providers
  note sync --provider telegram   Sync specific provider
  note status                      Show sync status
  note -?                          Show this help

Examples:
  note "Quick meeting note"
  note add "Multi-line note
  with proper formatting"
  note today~1                     # yesterday's notes
  note week~2                      # 2 weeks ago
  note search "standup"            # find notes containing "standup"

Notes are stored as configured (default: ~/.note-app-files/notes.json)
"""
        print(help_text.strip())
    
    def add_note(self, content: str):
        """Add note and show confirmation"""
        note_id = self.nm.add_note(content)
        dt = datetime.now()
        print(f"✓ Note added [{dt.strftime('%H:%M')}]: {content}")
        
        self.show_sync_warnings()
    
    def list_notes(self):
        """List recent notes"""
        notes = self.nm.get_recent_notes()
        output = OutputFormatter.format_note_list(notes, f"Last {len(notes)} notes:")
        print(output)
        
        self.show_sync_warnings()
    
    def show_today(self, days_ago: int = 0):
        """Show notes for today or N days ago"""
        target_date = (datetime.now() - timedelta(days=days_ago)).date()
        notes = self.nm.get_notes_for_date(target_date)
        output = OutputFormatter.format_today_notes(notes, days_ago, target_date)
        print(output)
        
        self.show_sync_warnings()
    
    def show_week(self, weeks_ago: int = 0):
        """Show notes for current week or N weeks ago, grouped by day"""
        today = datetime.now()
        
        days_since_monday = today.weekday()
        start_of_current_week = today - timedelta(days=days_since_monday)
        start_of_target_week = start_of_current_week - timedelta(weeks=weeks_ago)
        end_of_target_week = start_of_target_week + timedelta(days=6)
        
        notes = self.nm.get_notes_for_date_range(
            start_of_target_week.date(), 
            end_of_target_week.date()
        )
        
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
        
        self.show_sync_warnings()
    
    def search_notes(self, query: str):
        """Search notes by content"""
        found = self.nm.search_notes(query)
        
        if not found:
            print(f"No notes found containing: '{query}'")
            self.show_sync_warnings()
            return
        
        output = OutputFormatter.format_note_list(
            found, 
            f"Found {len(found)} note(s) containing '{query}':"
        )
        print(output)
        
        self.show_sync_warnings()
    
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
        
        self.show_sync_warnings()
    
    def sync_providers(self, provider_name: str = None):
        """Sync providers"""
        if not self.sm:
            print("Sync not available - no sync manager configured")
            return
        
        if provider_name:
            result = self.sm.sync_provider(provider_name)
            if result.error:
                print(f"Sync failed: {result.error}")
            else:
                print(f"✓ Synced {len(result.new_notes)} notes from {provider_name}")
                if result.unauthorized_attempts:
                    print(f"⚠️  {len(result.unauthorized_attempts)} unauthorized access attempts")
        else:
            results = self.sm.sync_all_providers()
            total_notes = sum(len(result.new_notes) for result in results.values())
            print(f"✓ Synced {total_notes} notes from {len(results)} providers")
            
            for name, result in results.items():
                if result.error:
                    print(f"  {name}: Error - {result.error}")
                elif result.new_notes:
                    print(f"  {name}: {len(result.new_notes)} new notes")
        
        self.show_sync_warnings()
    
    def show_status(self):
        """Show sync status"""
        if not self.sm:
            print("Sync not available - no sync manager configured")
            return
        
        warnings = self.sm.get_sync_warnings()
        if warnings:
            print("Sync Status:\n")
            for warning in warnings:
                print(f"  {warning}")
        else:
            print("✓ All sync providers healthy")
    
    def show_sync_warnings(self):
        """Show sync warnings if any"""
        if not self.sm:
            return
        
        warnings = self.sm.get_sync_warnings()
        if warnings:
            print()
            for warning in warnings[:3]:  # Limit to top 3 warnings
                print(warning)