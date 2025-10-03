import os
import signal
import sys
import time
import atexit
from datetime import datetime
from typing import Optional

from ..core.sync_manager import SyncManager
from ..config.app_config_manager import AppConfigManager
from ..config.daemon_state_manager import DaemonStateManager


class SyncDaemon:
    """Multi-provider sync daemon"""
    
    def __init__(self, sync_manager: SyncManager, app_config_manager: AppConfigManager, daemon_state_manager: DaemonStateManager):
        self.sync_manager = sync_manager
        self.app_config_manager = app_config_manager
        self.daemon_state_manager = daemon_state_manager
        self.running = False
        self.pid = None
    
    def start(self, override_interval: Optional[int] = None, foreground: bool = False) -> None:
        """Start daemon"""
        if self.is_running():
            print("Daemon is already running")
            return
        
        config = self.app_config_manager.load_config()
        sync_providers = config.get("sync_providers", {})
        
        active_providers = [
            name for name, provider_config in sync_providers.items()
            if provider_config.get("enabled", False)
        ]
        
        if not active_providers:
            print("No enabled sync providers found")
            return
        
        default_interval = min(
            provider_config.get('sync_interval_minutes', 10)
            for provider_config in sync_providers.values()
            if provider_config.get("enabled", False)
        )
        
        interval = override_interval or default_interval
        
        if foreground:
            print(f"Starting sync daemon in foreground with {len(active_providers)} providers (interval: {interval}m)")
            self._run_daemon(interval, active_providers)
        else:
            print(f"Starting sync daemon in background with {len(active_providers)} providers (interval: {interval}m)")
            self._daemonize()
            self._run_daemon(interval, active_providers)
    
    def stop(self) -> None:
        """Stop daemon"""
        daemon_state = self.daemon_state_manager.load_daemon_state()
        pid = daemon_state.get('pid')
        
        if pid and self._is_process_running(pid):
            try:
                os.kill(pid, signal.SIGTERM)
                print(f"Sent stop signal to daemon (PID: {pid})")
            except ProcessLookupError:
                print("Daemon process not found")
        else:
            print("Daemon is not running")
        
        daemon_state['status'] = 'stopped'
        daemon_state['stopped_at'] = datetime.now().isoformat()
        self.daemon_state_manager.save_daemon_state(daemon_state)
    
    def restart(self) -> None:
        """Restart daemon"""
        self.stop()
        time.sleep(2)
        self.start()
    
    def is_running(self) -> bool:
        """Check if daemon is running"""
        daemon_state = self.daemon_state_manager.load_daemon_state()
        pid = daemon_state.get('pid')
        
        if not pid:
            return False
        
        return self._is_process_running(pid)
    
    def status(self) -> dict:
        """Get daemon status"""
        daemon_state = self.daemon_state_manager.load_daemon_state()
        
        if not daemon_state:
            return {'status': 'not_started', 'message': 'Daemon has never been started'}
        
        pid = daemon_state.get('pid')
        if pid and self._is_process_running(pid):
            return {
                'status': 'running',
                'pid': pid,
                'started_at': daemon_state.get('started_at'),
                'sync_interval': daemon_state.get('sync_interval'),
                'active_providers': daemon_state.get('active_providers', [])
            }
        else:
            return {
                'status': 'stopped',
                'last_run': daemon_state.get('started_at'),
                'stopped_at': daemon_state.get('stopped_at')
            }
    
    def _daemonize(self) -> None:
        """Daemonize the process (fork and detach)"""
        try:
            # First fork
            pid = os.fork()
            if pid > 0:
                # Parent process - print PID and exit
                print(f"✓ Daemon started successfully (PID: {pid})")
                sys.exit(0)
        except OSError as e:
            print(f"Fork failed: {e}")
            sys.exit(1)
        
        # Decouple from parent environment
        os.chdir("/")
        os.setsid()
        os.umask(0)
        
        try:
            # Second fork
            pid = os.fork()
            if pid > 0:
                # Parent process - exit
                sys.exit(0)
        except OSError as e:
            print(f"Second fork failed: {e}")
            sys.exit(1)
        
        # Redirect standard file descriptors
        sys.stdout.flush()
        sys.stderr.flush()
        
        # Redirect to /dev/null
        with open('/dev/null', 'r') as si:
            os.dup2(si.fileno(), sys.stdin.fileno())
        with open('/dev/null', 'w') as so:
            os.dup2(so.fileno(), sys.stdout.fileno())
        with open('/dev/null', 'w') as se:
            os.dup2(se.fileno(), sys.stderr.fileno())
    
    def _run_daemon(self, interval_minutes: int, active_providers: list) -> None:
        """Run the actual daemon process"""
        daemon_state = {
            'pid': os.getpid(),
            'started_at': datetime.now().isoformat(),
            'config_loaded_at': datetime.now().isoformat(),
            'sync_interval': interval_minutes,
            'status': 'running',
            'active_providers': active_providers
        }
        self.daemon_state_manager.save_daemon_state(daemon_state)
        
        # Setup signal handlers and cleanup
        self._setup_signal_handlers()
        atexit.register(self._cleanup_on_exit)
        
        self.running = True
        self.run_sync_loop(interval_minutes)
    
    def run_sync_loop(self, interval_minutes: int) -> None:
        """Run continuous sync loop"""        
        while self.running:
            try:
                # Create fresh service stack for each sync cycle to avoid stale cache issues
                from ..di.service_configurator import ServiceConfigurator
                from ..plugins.command_system import PluginManager
                container = ServiceConfigurator.create_configured_container()

                # Initialize plugin system for this sync cycle
                container.get(PluginManager)

                fresh_sync_manager = container.get(SyncManager)
                
                # Perform sync with fresh data
                results = fresh_sync_manager.sync_all_providers()
                
                # Log results (will go to /dev/null in daemon mode)
                total_new_notes = sum(len(result.new_messages) for result in results.values())
                
                for provider_name, result in results.items():
                    if result.error:
                        pass  # Could log to a file if needed
                    elif result.unauthorized_attempts:
                        pass  # Could log security events if needed
                
                # Sleep in smaller intervals to be more responsive to signals
                sleep_time = interval_minutes * 60
                while sleep_time > 0 and self.running:
                    time.sleep(min(5, sleep_time))  # Sleep in 5-second chunks
                    sleep_time -= 5
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                # Sleep and continue on errors, also in chunks for responsiveness
                sleep_time = 30
                while sleep_time > 0 and self.running:
                    time.sleep(min(5, sleep_time))
                    sleep_time -= 5
        
        self._cleanup_on_exit()
    
    def _cleanup_on_exit(self) -> None:
        """Clean up daemon state on exit"""
        self.running = False
        daemon_state = self.daemon_state_manager.load_daemon_state()
        daemon_state['status'] = 'stopped'
        daemon_state['stopped_at'] = datetime.now().isoformat()
        self.daemon_state_manager.save_daemon_state(daemon_state)
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            self.running = False
            # Force cleanup and exit
            self._cleanup_on_exit()
            sys.exit(0)
        
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
    
    def _is_process_running(self, pid: int) -> bool:
        """Check if process with given PID is running"""
        try:
            os.kill(pid, 0)
            return True
        except (ProcessLookupError, PermissionError):
            return False