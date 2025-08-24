from ..daemon.sync_daemon import SyncDaemon


class DaemonCLI:
    """Daemon control CLI"""
    
    def __init__(self, sync_daemon: SyncDaemon):
        self.daemon = sync_daemon
    
    def show_help(self):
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
    
    def start_daemon(self, interval: int = None, foreground: bool = False):
        """Start the daemon"""
        try:
            self.daemon.start(interval, foreground)
        except KeyboardInterrupt:
            print("\nDaemon stopped by user")
        except Exception as e:
            print(f"Failed to start daemon: {e}")
    
    def stop_daemon(self):
        """Stop the daemon"""
        self.daemon.stop()
    
    def restart_daemon(self):
        """Restart the daemon"""
        self.daemon.restart()
    
    def show_status(self):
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