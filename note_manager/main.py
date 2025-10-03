#!/usr/bin/env python3
"""
Console Note Manager - Main Entry Point
"""

import argparse
import sys

from .di.service_configurator import ServiceConfigurator
from .cli.note_cli import NoteCLI


def main():
    """Main entry point for note CLI"""
    # Initialize components via DI container
    container = ServiceConfigurator.create_configured_container()
    cli = container.get(NoteCLI)

    # Initialize plugin system (triggers lazy loading and singleton setup)
    from .plugins.command_system import PluginManager
    container.get(PluginManager)
    
    if len(sys.argv) == 1:
        cli.show_help()
        return
    
    # Handle help flag
    if sys.argv[1] == '-?':
        cli.show_help()
        return
    
    # Handle direct note addition (shorthand)
    if len(sys.argv) == 2 and not sys.argv[1].startswith('-') and sys.argv[1] not in ['list', 'today', 'week', 'sync', 'status', 'backup', 'restore', 'backups', 'review', 'track']:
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
    
    elif args.command == 'backup':
        cli.command_registry.execute('backup')
    
    elif args.command == 'restore':
        # Handle optional backup file argument
        backup_file = args.content if hasattr(args, 'content') and args.content else None
        cli.command_registry.execute('restore', backup_file=backup_file)
    
    elif args.command == 'backups':
        cli.command_registry.execute('backups')
    
    elif args.command == 'review':
        # Handle review command with optional time argument
        time_arg = args.content if args.content else 'today'
        cli.command_registry.execute('review', time_arg=time_arg)
    
    elif args.command == 'track':
        # Handle time tracking commands
        from .cli.time_tracking_cli import TimeTrackingCLI
        from .services.time_tracking_service import TimeTrackingService
        from .storage.sqlite_time_storage import SqliteTimeStorage
        from .config.time_tracking_config_manager import TimeTrackingConfigManager
        from .models.time_entry import TimeWindow
        
        # Get dependencies from container
        from .config.path_manager import PathManager
        path_manager = container.get(PathManager)
        
        # Set up time tracking components
        config_manager = TimeTrackingConfigManager(path_manager)
        storage = SqliteTimeStorage(path_manager)
        window = config_manager.get_time_window()
        service = TimeTrackingService(storage, window)
        time_cli = TimeTrackingCLI(service)
        
        # Handle the track command
        track_args = [args.content] if args.content else []
        track_args.extend(unknown)
        result = time_cli.handle_track_command(track_args)
        print(result)
    
    else:
        print(f"Unknown command: {args.command}")
        cli.show_help()


if __name__ == '__main__':
    main()