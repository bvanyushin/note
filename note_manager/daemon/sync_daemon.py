import os
import signal
import sys
import time
from datetime import datetime
from typing import Optional

from ..core.sync_manager import SyncManager
from ..core.config_manager import ConfigManager


class SyncDaemon:
    """Multi-provider sync daemon"""
    
    def __init__(self, sync_manager: SyncManager, config_manager: ConfigManager):
        self.sync_manager = sync_manager
        self.config_manager = config_manager
        self.running = False
        self.pid = None
    
    def start(self, override_interval: Optional[int] = None) -> None:
        """Start daemon"""
        if self.is_running():
            print("Daemon is already running")
            return
        
        config = self.config_manager.load_config()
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
        
        daemon_state = {
            'pid': os.getpid(),
            'started_at': datetime.now().isoformat(),
            'config_loaded_at': datetime.now().isoformat(),
            'sync_interval': interval,
            'status': 'starting',
            'active_providers': active_providers
        }
        self.config_manager.save_daemon_state(daemon_state)
        
        print(f"Starting sync daemon with {len(active_providers)} providers (interval: {interval}m)")
        
        self._setup_signal_handlers()
        
        self.running = True
        daemon_state['status'] = 'running'
        self.config_manager.save_daemon_state(daemon_state)
        
        self.run_sync_loop(interval)
    
    def stop(self) -> None:
        """Stop daemon"""
        daemon_state = self.config_manager.load_daemon_state()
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
        self.config_manager.save_daemon_state(daemon_state)
    
    def restart(self) -> None:
        """Restart daemon"""
        self.stop()
        time.sleep(2)
        self.start()
    
    def is_running(self) -> bool:
        """Check if daemon is running"""
        daemon_state = self.config_manager.load_daemon_state()
        pid = daemon_state.get('pid')
        
        if not pid:
            return False
        
        return self._is_process_running(pid)
    
    def status(self) -> dict:
        """Get daemon status"""
        daemon_state = self.config_manager.load_daemon_state()
        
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
    
    def run_sync_loop(self, interval_minutes: int) -> None:
        """Run continuous sync loop"""
        print(f"Sync daemon running (PID: {os.getpid()})")
        
        while self.running:
            try:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Running sync...")
                results = self.sync_manager.sync_all_providers()
                
                total_new_notes = sum(len(result.new_notes) for result in results.values())
                if total_new_notes > 0:
                    print(f"Synced {total_new_notes} new notes")
                
                for provider_name, result in results.items():
                    if result.error:
                        print(f"  {provider_name}: Error - {result.error}")
                    elif result.new_notes:
                        print(f"  {provider_name}: {len(result.new_notes)} new notes")
                    
                    if result.unauthorized_attempts:
                        print(f"  {provider_name}: {len(result.unauthorized_attempts)} unauthorized attempts")
                
                time.sleep(interval_minutes * 60)
                
            except KeyboardInterrupt:
                print("\nReceived interrupt signal")
                break
            except Exception as e:
                print(f"Sync error: {e}")
                time.sleep(30)
        
        self.running = False
        daemon_state = self.config_manager.load_daemon_state()
        daemon_state['status'] = 'stopped'
        daemon_state['stopped_at'] = datetime.now().isoformat()
        self.config_manager.save_daemon_state(daemon_state)
        
        print("Sync daemon stopped")
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            print(f"\nReceived signal {signum}")
            self.running = False
        
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
    
    def _is_process_running(self, pid: int) -> bool:
        """Check if process with given PID is running"""
        try:
            os.kill(pid, 0)
            return True
        except (ProcessLookupError, PermissionError):
            return False