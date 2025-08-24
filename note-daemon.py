#!/usr/bin/env python3
"""
Console Note Manager - Daemon Entry Point
"""

import argparse
import sys

from note_manager.storage.json_storage import JsonStorageBackend
from note_manager.core.note_manager import NoteManager
from note_manager.core.config_manager import ConfigManager
from note_manager.core.sync_manager import SyncManager
from note_manager.sync.telegram_sync import TelegramSyncProvider
from note_manager.daemon.sync_daemon import SyncDaemon
from note_manager.cli.daemon_cli import DaemonCLI


def setup_storage(config_manager: ConfigManager) -> JsonStorageBackend:
    """Setup storage backend from configuration"""
    storage_config = config_manager.get_storage_config()
    file_path = storage_config.get('file_path')
    return JsonStorageBackend(file_path)


def setup_sync_manager(note_manager: NoteManager, config_manager: ConfigManager) -> SyncManager:
    """Setup sync manager with enabled providers"""
    sync_manager = SyncManager(note_manager, config_manager)
    
    # Register Telegram provider if configured
    telegram_config = config_manager.get_sync_provider_config('telegram')
    if telegram_config and telegram_config.get('enabled'):
        bot_token = telegram_config.get('bot_token')
        allowed_user_id = telegram_config.get('allowed_user_id')
        
        if bot_token and allowed_user_id:
            telegram_provider = TelegramSyncProvider(bot_token, allowed_user_id)
            sync_manager.register_provider('telegram', telegram_provider)
    
    return sync_manager


def main():
    """Main entry point for daemon CLI"""
    parser = argparse.ArgumentParser(description='Note Manager Sync Daemon', add_help=False)
    parser.add_argument('--start', action='store_true', help='Start daemon')
    parser.add_argument('--stop', action='store_true', help='Stop daemon')
    parser.add_argument('--restart', action='store_true', help='Restart daemon')
    parser.add_argument('--status', action='store_true', help='Show daemon status')
    parser.add_argument('--foreground', action='store_true', help='Run in foreground (for debugging)')
    parser.add_argument('--interval', type=int, help='Override sync interval (minutes)')
    parser.add_argument('-?', action='store_true', help='Show help')
    
    args = parser.parse_args()
    
    # Initialize components
    config_manager = ConfigManager()
    storage = setup_storage(config_manager)
    note_manager = NoteManager(storage)
    sync_manager = setup_sync_manager(note_manager, config_manager)
    sync_daemon = SyncDaemon(sync_manager, config_manager)
    daemon_cli = DaemonCLI(sync_daemon)
    
    # Handle commands
    if getattr(args, '?'):
        daemon_cli.show_help()
    elif args.start:
        daemon_cli.start_daemon(args.interval, args.foreground)
    elif args.stop:
        daemon_cli.stop_daemon()
    elif args.restart:
        daemon_cli.restart_daemon()
    elif args.status:
        daemon_cli.show_status()
    else:
        daemon_cli.show_help()


if __name__ == '__main__':
    main()