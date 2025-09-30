from .base import CommandRegistry
from .note_commands import (
    AddNoteCommand, ListNotesCommand, ShowTodayCommand, ShowWeekCommand,
    SearchNotesCommand, SyncNotesCommand, ShowStatusCommand, ShowHelpCommand,
    BackupNotesCommand, RestoreNotesCommand, ListBackupsCommand, BackupStatusCommand
)
from .review_command import ReviewNotesCommand
from .daemon_commands import (
    StartDaemonCommand, StopDaemonCommand, RestartDaemonCommand,
    DaemonStatusCommand, DaemonHelpCommand
)


def create_note_command_registry(note_manager, sync_manager, backup_manager, review_engine, output_formatter, line_processor, plugin_manager=None) -> CommandRegistry:
    """Create and configure command registry for note CLI"""
    registry = CommandRegistry()
    
    # Register note commands
    registry.register('add', AddNoteCommand(note_manager, sync_manager))
    registry.register('list', ListNotesCommand(note_manager, sync_manager))
    registry.register('today', ShowTodayCommand(note_manager, sync_manager))
    registry.register('week', ShowWeekCommand(note_manager, sync_manager))
    registry.register('search', SearchNotesCommand(note_manager, sync_manager))
    registry.register('sync', SyncNotesCommand(sync_manager))
    registry.register('status', ShowStatusCommand(sync_manager))
    registry.register('backup', BackupNotesCommand(backup_manager))
    registry.register('restore', RestoreNotesCommand(backup_manager))
    registry.register('backups', ListBackupsCommand(backup_manager))
    registry.register('review', ReviewNotesCommand(note_manager, review_engine, output_formatter, line_processor))
    registry.register('help', ShowHelpCommand(registry, plugin_manager))
    
    return registry


def create_daemon_command_registry(sync_daemon) -> CommandRegistry:
    """Create and configure command registry for daemon CLI"""
    registry = CommandRegistry()
    
    # Register daemon commands
    registry.register('start', StartDaemonCommand(sync_daemon))
    registry.register('stop', StopDaemonCommand(sync_daemon))
    registry.register('restart', RestartDaemonCommand(sync_daemon))
    registry.register('status', DaemonStatusCommand(sync_daemon))
    registry.register('help', DaemonHelpCommand(registry))
    
    return registry