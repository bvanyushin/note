import argparse
import sys
from datetime import datetime, timedelta

from ..core.note_manager import NoteManager
from ..core.sync_manager import SyncManager
from ..core.review_engine import ReviewEngine
from ..core.line_processor import LineProcessor
from ..formatting.output_formatter import OutputFormatter
from ..backup.backup_manager import BackupManager
from ..commands.factories import create_note_command_registry
from ..plugins.command_system import PluginManager


class NoteCLI:
    """Command-line interface handler"""
    
    def __init__(self, note_manager: NoteManager, sync_manager: SyncManager = None, backup_manager: BackupManager = None, review_engine: ReviewEngine = None, output_formatter: OutputFormatter = None, line_processor: LineProcessor = None, plugin_manager: PluginManager = None):
        self.nm = note_manager
        self.sm = sync_manager
        self.command_registry = create_note_command_registry(note_manager, sync_manager, backup_manager, review_engine, output_formatter, line_processor, plugin_manager)
    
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
        return self.command_registry.execute('help')
    
    def add_note(self, content: str):
        """Add note and show confirmation"""
        return self.command_registry.execute('add', content=content)
    
    def list_notes(self):
        """List recent notes"""
        return self.command_registry.execute('list')
    
    def show_today(self, days_ago: int = 0):
        """Show notes for today or N days ago"""
        return self.command_registry.execute('today', days_ago=days_ago)
    
    def show_week(self, weeks_ago: int = 0):
        """Show notes for current week or N weeks ago, grouped by day"""
        return self.command_registry.execute('week', weeks_ago=weeks_ago)
    
    def search_notes(self, query: str):
        """Search notes by content"""
        return self.command_registry.execute('search', query=query)
    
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
        return self.command_registry.execute('sync', provider=provider_name)
    
    def show_status(self):
        """Show sync status"""
        return self.command_registry.execute('status')
    
    def show_sync_warnings(self):
        """Show sync warnings if any"""
        if not self.sm:
            return
        
        warnings = self.sm.get_sync_warnings()
        if warnings:
            print()
            for warning in warnings[:3]:  # Limit to top 3 warnings
                print(warning)