import json
from typing import Dict, Any

from .path_manager import PathManager


class SyncStateManager:
    """Manages sync provider state and tracking"""
    
    def __init__(self, path_manager: PathManager):
        self.path_manager = path_manager
    
    def load_sync_state(self) -> Dict[str, Any]:
        """Load sync state for all providers"""
        sync_state_file = self.path_manager.sync_state_file
        
        if not sync_state_file.exists():
            return {}
        
        try:
            with open(sync_state_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    
    def save_sync_state(self, state: Dict[str, Any]) -> None:
        """Save sync state for all providers"""
        sync_state_file = self.path_manager.sync_state_file
        
        try:
            with open(sync_state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving sync state: {e}")
    
    def get_provider_state(self, provider_name: str) -> Dict[str, Any]:
        """Get state for a specific sync provider"""
        sync_state = self.load_sync_state()
        return sync_state.get(provider_name, {})
    
    def update_provider_state(self, provider_name: str, state: Dict[str, Any]) -> None:
        """Update state for a specific sync provider"""
        sync_state = self.load_sync_state()
        sync_state[provider_name] = state
        self.save_sync_state(sync_state)
    
    def clear_provider_state(self, provider_name: str) -> None:
        """Clear state for a specific sync provider"""
        sync_state = self.load_sync_state()
        if provider_name in sync_state:
            del sync_state[provider_name]
            self.save_sync_state(sync_state)