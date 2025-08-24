import json
from typing import Dict, Any, Optional
from datetime import datetime

from .path_manager import PathManager


class DaemonStateManager:
    """Manages daemon lifecycle state and status"""
    
    def __init__(self, path_manager: PathManager):
        self.path_manager = path_manager
    
    def load_daemon_state(self) -> Dict[str, Any]:
        """Load daemon state"""
        daemon_state_file = self.path_manager.daemon_state_file
        
        if not daemon_state_file.exists():
            return {}
        
        try:
            with open(daemon_state_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    
    def save_daemon_state(self, state: Dict[str, Any]) -> None:
        """Save daemon state"""
        daemon_state_file = self.path_manager.daemon_state_file
        
        try:
            with open(daemon_state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving daemon state: {e}")
    
    def update_daemon_status(self, status: str, **kwargs) -> None:
        """Update daemon status with additional fields"""
        state = self.load_daemon_state()
        state['status'] = status
        
        # Add timestamp for status changes
        if status == 'running':
            state['started_at'] = datetime.now().isoformat()
        elif status == 'stopped':
            state['stopped_at'] = datetime.now().isoformat()
        
        # Add any additional fields
        for key, value in kwargs.items():
            state[key] = value
        
        self.save_daemon_state(state)
    
    def get_daemon_pid(self) -> Optional[int]:
        """Get current daemon PID"""
        state = self.load_daemon_state()
        return state.get('pid')
    
    def set_daemon_pid(self, pid: int) -> None:
        """Set daemon PID"""
        state = self.load_daemon_state()
        state['pid'] = pid
        self.save_daemon_state(state)
    
    def clear_daemon_state(self) -> None:
        """Clear all daemon state"""
        self.save_daemon_state({})