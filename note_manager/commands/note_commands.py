from datetime import datetime, timedelta
from typing import Any

from .base import Command
from ..core.note_manager import NoteManager
from ..core.sync_manager import SyncManager
from ..formatting.output_formatter import OutputFormatter
from ..backup.backup_manager import BackupManager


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

        if note_id is None:
            # Note was not created (command-only content)
            print("✓ Command executed (no note created)")
        else:
            # Get the created note to show cleaned content
            note = next((n for n in self.note_manager.notes if n.id == note_id), None)
            dt = datetime.now()
            if note:
                # Show header if exists, otherwise show content
                display_content = note.header if note.header else note.content
                print(f"✓ Note added [{dt.strftime('%H:%M')}]: {display_content}")
            else:
                print(f"✓ Note added [{dt.strftime('%H:%M')}]")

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
                print(f"✓ Synced {len(result.new_messages)} notes from {provider}")
                if result.unauthorized_attempts:
                    print(f"⚠️  {len(result.unauthorized_attempts)} unauthorized access attempts")
        else:
            results = self.sync_manager.sync_all_providers()
            total_notes = sum(len(result.new_messages) for result in results.values())
            print(f"✓ Synced {total_notes} notes from {len(results)} providers")

            for name, result in results.items():
                if result.error:
                    print(f"  {name}: Error - {result.error}")
                elif result.new_messages:
                    print(f"  {name}: {len(result.new_messages)} new notes")
    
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
    
    def __init__(self, command_registry, plugin_manager=None):
        self.command_registry = command_registry
        self.plugin_manager = plugin_manager
    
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
  note backup                      Create backup of notes and config
  note restore                     Restore from backup (interactive)
  note backups                     List available backups
  note review [today|week][~N]     Review and edit notes line-by-line
  note -?                          Show this help

Examples:
  note "Meeting with John about project X"
  note add "Multi-line note
  can span several lines
  like this"
  note today~3                     # Notes from 3 days ago
  note week~1                      # Last week's notes
  note search "meeting"            # Find notes containing "meeting"
  note review today~1              # Review yesterday's notes line-by-line
  note review week                 # Review this week's notes

Configuration stored in: ~/.note-app-files/
"""
        print(help_text.strip())
        
        # Show plugin help sections
        if self.plugin_manager and self.plugin_manager.help_sections:
            for section_name, help_content in self.plugin_manager.help_sections.items():
                print(f"\n{section_name}:")
                print(help_content)
    
    def get_description(self) -> str:
        return "Show help message"


class BackupNotesCommand(Command):
    """Command to backup notes and configuration"""
    
    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
    
    def execute(self, provider: str = None, **kwargs) -> Any:
        """Create a backup using specified or default provider"""
        result = self.backup_manager.create_backup(provider)
        
        if result.success:
            print(f"✓ {result.message}")
            print(f"  Size: {result.backup_info.size_bytes // 1024}KB")
            if 'notes_count' in result.backup_info.metadata:
                print(f"  Notes backed up: {result.backup_info.metadata['notes_count']}")
            print(f"  Provider: {result.backup_info.provider}")
        else:
            print(f"❌ Backup failed: {result.error}")
    
    def get_description(self) -> str:
        return "Create backup using configured provider"


class RestoreNotesCommand(Command):
    """Command to restore notes from backup"""
    
    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
    
    def execute(self, backup_file: str = None, provider: str = None, **kwargs) -> Any:
        """Restore notes from backup"""
        
        # If no specific backup provided, use most recent
        if not backup_file:
            backup_info = self.backup_manager.get_most_recent_backup(provider)
            if not backup_info:
                print("❌ No backups found")
                print("   Create a backup first with: note backup")
                return
            backup_file = backup_info.id
            print(f"Using most recent backup: {backup_info.name}")
        
        # Create confirmation callback
        def confirm_restore(backup_info):
            print(f"⚠️  This will replace all current notes and configuration!")
            print(f"   Restoring from: {backup_info.name}")
            print(f"   Provider: {backup_info.provider}")
            print(f"   Created: {backup_info.created_at.strftime('%Y-%m-%d %H:%M')}")
            
            response = input("Continue? (y/N): ").strip().lower()
            return response == 'y'
        
        # Perform restore
        result = self.backup_manager.restore_backup(backup_file, provider, confirm_restore)
        
        if result.success:
            print(f"✓ Restore complete! {len(result.restored_files)} files restored")
            if result.message:
                print(f"✓ {result.message}")
        elif result.message == "Restore cancelled by user":
            print("Restore cancelled.")
        else:
            print(f"❌ Restore failed: {result.error}")
    
    def get_description(self) -> str:
        return "Restore notes from backup"


class ListBackupsCommand(Command):
    """Command to list available backups"""
    
    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
    
    def execute(self, provider: str = None, **kwargs) -> Any:
        """List available backups from all or specific provider"""
        backups = self.backup_manager.list_backups(provider)
        
        if not backups:
            if provider:
                print(f"No backups found for provider: {provider}")
            else:
                print("No backups found.")
                print("Create a backup with: note backup")
            return
        
        # Group backups by provider for better display
        providers = {}
        for backup in backups:
            if backup.provider not in providers:
                providers[backup.provider] = []
            providers[backup.provider].append(backup)
        
        print(f"\nAvailable backups ({len(backups)} total):")
        print("=" * 70)
        
        for provider_name, provider_backups in providers.items():
            print(f"\n📁 Provider: {provider_name} ({len(provider_backups)} backups)")
            
            for backup in provider_backups:
                size_kb = backup.size_bytes // 1024
                backup_type = backup.metadata.get('type', 'unknown')
                notes_count = backup.metadata.get('notes_count', '?')
                
                print(f"  {backup.name}")
                print(f"    Size: {size_kb}KB | Created: {backup.created_at.strftime('%Y-%m-%d %H:%M')} | Type: {backup_type} | Notes: {notes_count}")
    
    def get_description(self) -> str:
        return "List available backups from all providers"


class BackupStatusCommand(Command):
    """Command to show backup provider status"""
    
    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
    
    def execute(self, **kwargs) -> Any:
        """Show backup provider status"""
        providers_status = self.backup_manager.get_backup_providers_status()
        
        if not providers_status:
            print("No backup providers configured.")
            return
        
        print(f"\nBackup Providers Status ({len(providers_status)} providers):")
        print("=" * 60)
        
        for name, status in providers_status.items():
            status_icon = "✓" if status['configured'] else "❌"
            default_text = " (default)" if status['is_default'] else ""
            
            print(f"{status_icon} {name}{default_text}")
            print(f"  Configured: {status['configured']}")
            print(f"  Backups available: {status['backup_count']}")
    
    def get_description(self) -> str:
        return "Show backup provider configuration status"