#!/usr/bin/env python3
"""
Console Note Manager - Daemon Entry Point
"""

import argparse
import sys

from note_manager.di.service_configurator import ServiceConfigurator
from note_manager.cli.daemon_cli import DaemonCLI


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
    
    # Initialize components via DI container
    container = ServiceConfigurator.create_configured_container()
    daemon_cli = container.get(DaemonCLI)

    # Initialize plugin system (triggers lazy loading and singleton setup)
    from note_manager.plugins.command_system import PluginManager
    container.get(PluginManager)
    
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