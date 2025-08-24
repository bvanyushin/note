from datetime import datetime, timedelta
from typing import Any

from .base import Command
from ..core.note_manager import NoteManager
from ..core.sync_manager import SyncManager
from ..formatting.output_formatter import OutputFormatter


class SyncWarningMixin:
    """Mixin to handle sync warnings display"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sync_manager = getattr(self, 'sync_manager', None)
    
    def show_sync_warnings(self):
        """Show sync warnings if any"""
        if not self.sync_manager:
            return
        
        warnings = self.sync_manager.get_sync_warnings()
        if warnings:
            print()
            for warning in warnings[:3]:  # Limit to top 3 warnings
                print(warning)


class AddNoteCommand(SyncWarningMixin, Command):
    """Command to add a new note"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None):
        self.note_manager = note_manager
        self.sync_manager = sync_manager
    
    def execute(self, content: str, **kwargs) -> Any:
        """Add a new note"""
        note_id = self.note_manager.add_note(content)
        dt = datetime.now()
        print(f"✓ Note added [{dt.strftime('%H:%M')}]: {content}")
        self.show_sync_warnings()
    
    def get_description(self) -> str:
        return "Add a new note"


class ListNotesCommand(SyncWarningMixin, Command):
    """Command to list recent notes"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None):
        self.note_manager = note_manager
        self.sync_manager = sync_manager
    
    def execute(self, **kwargs) -> Any:
        """List recent notes"""
        notes = self.note_manager.get_recent_notes()
        output = OutputFormatter.format_note_list(notes, f"Last {len(notes)} notes:")
        print(output)
        self.show_sync_warnings()
    
    def get_description(self) -> str:
        return "Show recent notes"


class ShowTodayCommand(SyncWarningMixin, Command):
    """Command to show today's notes"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None):
        self.note_manager = note_manager
        self.sync_manager = sync_manager
    
    def execute(self, days_ago: int = 0, **kwargs) -> Any:
        """Show today's notes (or N days ago)"""
        target_date = (datetime.now() - timedelta(days=days_ago)).date()
        notes = self.note_manager.get_notes_for_date(target_date)
        output = OutputFormatter.format_today_notes(notes, days_ago, target_date)
        print(output)
        self.show_sync_warnings()
    
    def get_description(self) -> str:
        return "Show today's notes"


class ShowWeekCommand(SyncWarningMixin, Command):
    """Command to show current week's notes"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None):
        self.note_manager = note_manager
        self.sync_manager = sync_manager
    
    def execute(self, weeks_ago: int = 0, **kwargs) -> Any:
        """Show current week's notes (or N weeks ago)"""
        today = datetime.now()
        
        days_since_monday = today.weekday()
        start_of_current_week = today - timedelta(days=days_since_monday)
        start_of_target_week = start_of_current_week - timedelta(weeks=weeks_ago)
        end_of_target_week = start_of_target_week + timedelta(days=6)
        
        notes = self.note_manager.get_notes_for_date_range(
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
    
    def get_description(self) -> str:
        return "Show current week's notes"


class SearchNotesCommand(SyncWarningMixin, Command):
    """Command to search notes"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None):
        self.note_manager = note_manager
        self.sync_manager = sync_manager
    
    def execute(self, query: str, **kwargs) -> Any:
        """Search notes by content"""
        found = self.note_manager.search_notes(query)
        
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
    
    def get_description(self) -> str:
        return "Search notes by content"


class SyncNotesCommand(Command):
    """Command to sync notes"""
    
    def __init__(self, sync_manager: SyncManager):
        self.sync_manager = sync_manager
    
    def execute(self, provider: str = None, **kwargs) -> Any:
        """Sync notes from providers"""
        if not self.sync_manager:
            print("Sync not available - no sync manager configured")
            return
        
        if provider:
            result = self.sync_manager.sync_provider(provider)
            if result.error:
                print(f"Sync failed: {result.error}")
            else:
                print(f"✓ Synced {len(result.new_notes)} notes from {provider}")
                if result.unauthorized_attempts:
                    print(f"⚠️  {len(result.unauthorized_attempts)} unauthorized access attempts")
        else:
            results = self.sync_manager.sync_all_providers()
            total_notes = sum(len(result.new_notes) for result in results.values())
            print(f"✓ Synced {total_notes} notes from {len(results)} providers")
            
            for name, result in results.items():
                if result.error:
                    print(f"  {name}: Error - {result.error}")
                elif result.new_notes:
                    print(f"  {name}: {len(result.new_notes)} new notes")
    
    def get_description(self) -> str:
        return "Sync notes from configured providers"


class ShowStatusCommand(Command):
    """Command to show sync status"""
    
    def __init__(self, sync_manager: SyncManager):
        self.sync_manager = sync_manager
    
    def execute(self, **kwargs) -> Any:
        """Show sync status"""
        if not self.sync_manager:
            print("Sync not available - no sync manager configured")
            return
        
        warnings = self.sync_manager.get_sync_warnings()
        if warnings:
            print("Sync Status:\n")
            for warning in warnings:
                print(f"  {warning}")
        else:
            print("✓ All sync providers healthy")
    
    def get_description(self) -> str:
        return "Show sync provider status"


class ShowHelpCommand(Command):
    """Command to show help"""
    
    def __init__(self, command_registry):
        self.command_registry = command_registry
    
    def execute(self, **kwargs) -> Any:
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
  note "Meeting with John about project X"
  note add "Multi-line note
  can span several lines
  like this"
  note today~3                     # Notes from 3 days ago
  note week~1                      # Last week's notes
  note search "meeting"            # Find notes containing "meeting"

Configuration stored in: ~/.note-app-files/
"""
        print(help_text.strip())
    
    def get_description(self) -> str:
        return "Show help message"