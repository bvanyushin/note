from ..daemon.sync_daemon import SyncDaemon
from ..commands.factories import create_daemon_command_registry


class DaemonCLI:
    """Daemon control CLI"""
    
    def __init__(self, sync_daemon: SyncDaemon):
        self.daemon = sync_daemon
        self.command_registry = create_daemon_command_registry(sync_daemon)
    
    def show_help(self):
        """Show daemon help"""
        return self.command_registry.execute('help')
    
    def start_daemon(self, interval: int = None, foreground: bool = False):
        """Start the daemon"""
        return self.command_registry.execute('start', interval=interval, foreground=foreground)
    
    def stop_daemon(self):
        """Stop the daemon"""
        return self.command_registry.execute('stop')
    
    def restart_daemon(self):
        """Restart the daemon"""
        return self.command_registry.execute('restart')
    
    def show_status(self):
        """Show daemon status"""
        return self.command_registry.execute('status')