from typing import Any

from .base import Command
from ..daemon.sync_daemon import SyncDaemon


class StartDaemonCommand(Command):
    """Command to start the sync daemon"""
    
    def __init__(self, sync_daemon: SyncDaemon):
        self.daemon = sync_daemon
    
    def execute(self, interval: int = None, foreground: bool = False, **kwargs) -> Any:
        """Start the daemon"""
        try:
            self.daemon.start(interval, foreground)
        except KeyboardInterrupt:
            print("\nDaemon stopped by user")
        except Exception as e:
            print(f"Failed to start daemon: {e}")
    
    def get_description(self) -> str:
        return "Start daemon in background"


class StopDaemonCommand(Command):
    """Command to stop the sync daemon"""
    
    def __init__(self, sync_daemon: SyncDaemon):
        self.daemon = sync_daemon
    
    def execute(self, **kwargs) -> Any:
        """Stop the daemon"""
        self.daemon.stop()
    
    def get_description(self) -> str:
        return "Stop daemon"


class RestartDaemonCommand(Command):
    """Command to restart the sync daemon"""
    
    def __init__(self, sync_daemon: SyncDaemon):
        self.daemon = sync_daemon
    
    def execute(self, **kwargs) -> Any:
        """Restart the daemon"""
        self.daemon.restart()
    
    def get_description(self) -> str:
        return "Restart daemon (picks up config changes)"


class DaemonStatusCommand(Command):
    """Command to show daemon status"""
    
    def __init__(self, sync_daemon: SyncDaemon):
        self.daemon = sync_daemon
    
    def execute(self, **kwargs) -> Any:
        """Show daemon status"""
        status = self.daemon.status()
        
        if status['status'] == 'running':
            print(f"✓ Daemon running (PID: {status['pid']})")
            print(f"  Started: {status['started_at']}")
            print(f"  Interval: {status['sync_interval']} minutes")
            print(f"  Providers: {', '.join(status['active_providers'])}")
        elif status['status'] == 'stopped':
            print("⏸  Daemon stopped")
            if status.get('last_run'):
                print(f"  Last run: {status['last_run']}")
            if status.get('stopped_at'):
                print(f"  Stopped: {status['stopped_at']}")
        else:
            print("❓ Daemon status unknown")
            print(f"  {status.get('message', 'No additional information')}")
    
    def get_description(self) -> str:
        return "Show daemon status"


class DaemonHelpCommand(Command):
    """Command to show daemon help"""
    
    def __init__(self, command_registry):
        self.command_registry = command_registry
    
    def execute(self, **kwargs) -> Any:
        """Show daemon help"""
        help_text = """
note-daemon - Sync daemon control

Usage:
  note-daemon --start              Start daemon in background
  note-daemon --start --foreground Start daemon in foreground (for debugging)
  note-daemon --stop               Stop daemon  
  note-daemon --restart            Restart (picks up config changes)
  note-daemon --status             Show daemon status
  note-daemon --start --interval 5 Override sync interval (minutes)
  note-daemon -?                   Show this help

The daemon automatically syncs notes from enabled providers (like Telegram)
at configured intervals. By default, it runs in the background as a proper
daemon process.

Configuration is read from ~/.note-app-files/notes-config.json
"""
        print(help_text.strip())
    
    def get_description(self) -> str:
        return "Show daemon help"