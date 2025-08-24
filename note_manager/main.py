#!/usr/bin/env python3
"""
Console Note Manager - Main Entry Point
"""

import argparse
import sys

from .storage.json_storage import JsonStorageBackend
from .core.note_manager import NoteManager
from .config.path_manager import PathManager
from .config.app_config_manager import AppConfigManager
from .config.sync_state_manager import SyncStateManager
from .core.sync_manager import SyncManager
from .sync.telegram_sync import TelegramSyncProvider
from .cli.note_cli import NoteCLI


def setup_storage(app_config_manager: AppConfigManager) -> JsonStorageBackend:
    """Setup storage backend from configuration"""
    storage_config = app_config_manager.get_storage_config()
    file_path = storage_config.get('file_path')
    return JsonStorageBackend(file_path)


def setup_sync_manager(note_manager: NoteManager, app_config_manager: AppConfigManager, sync_state_manager: SyncStateManager) -> SyncManager:
    """Setup sync manager with enabled providers"""
    sync_manager = SyncManager(note_manager, app_config_manager, sync_state_manager)
    
    # Register Telegram provider if configured
    telegram_config = app_config_manager.get_sync_provider_config('telegram')
    if telegram_config and telegram_config.get('enabled'):
        bot_token = telegram_config.get('bot_token')
        allowed_user_id = telegram_config.get('allowed_user_id')
        
        if bot_token and allowed_user_id:
            telegram_provider = TelegramSyncProvider(bot_token, allowed_user_id)
            sync_manager.register_provider('telegram', telegram_provider)
    
    return sync_manager


def main():
    """Main entry point for note CLI"""
    if len(sys.argv) == 1:
        NoteCLI(None).show_help()
        return
    
    # Handle help flag
    if sys.argv[1] == '-?':
        NoteCLI(None).show_help()
        return
    
    # Initialize components
    path_manager = PathManager()
    app_config_manager = AppConfigManager(path_manager)
    sync_state_manager = SyncStateManager(path_manager)
    
    storage = setup_storage(app_config_manager)
    note_manager = NoteManager(storage)
    sync_manager = setup_sync_manager(note_manager, app_config_manager, sync_state_manager)
    cli = NoteCLI(note_manager, sync_manager)
    
    # Handle direct note addition (shorthand)
    if len(sys.argv) == 2 and not sys.argv[1].startswith('-') and sys.argv[1] not in ['list', 'today', 'week', 'sync', 'status']:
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
    parser.add_argument('--provider', help='Specific sync provider')
    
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
    
    elif args.command == 'sync':
        cli.sync_providers(args.provider)
    
    elif args.command == 'status':
        cli.show_status()
    
    else:
        print(f"Unknown command: {args.command}")
        cli.show_help()


if __name__ == '__main__':
    main()