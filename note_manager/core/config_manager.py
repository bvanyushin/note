import json
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """Handles all configuration files"""
    
    def __init__(self):
        self.app_dir = Path.home() / ".note-app-files"
        self.app_dir.mkdir(exist_ok=True)  # Create directory if it doesn't exist
        
        self.config_file = self.app_dir / "notes-config.json"
        self.sync_state_file = self.app_dir / "notes-sync-state.json"
        self.daemon_state_file = self.app_dir / "notes-daemon-state.json"
    
    def load_config(self) -> Dict[str, Any]:
        """Load main configuration"""
        if not self.config_file.exists():
            return self._get_default_config()
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load config from {self.config_file}: {e}")
            return self._get_default_config()
    
    def save_config(self, config: Dict[str, Any]) -> None:
        """Save main configuration"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving config: {e}")
    
    def load_sync_state(self) -> Dict[str, Any]:
        """Load sync state"""
        if not self.sync_state_file.exists():
            return {}
        
        try:
            with open(self.sync_state_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    
    def save_sync_state(self, state: Dict[str, Any]) -> None:
        """Save sync state"""
        try:
            with open(self.sync_state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving sync state: {e}")
    
    def load_daemon_state(self) -> Dict[str, Any]:
        """Load daemon state"""
        if not self.daemon_state_file.exists():
            return {}
        
        try:
            with open(self.daemon_state_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    
    def save_daemon_state(self, state: Dict[str, Any]) -> None:
        """Save daemon state"""
        try:
            with open(self.daemon_state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving daemon state: {e}")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            "storage": {
                "type": "json",
                "file_path": str(self.app_dir / "notes.json")
            },
            "sync_providers": {
                "telegram": {
                    "enabled": False,
                    "bot_token": "",
                    "allowed_user_id": None,
                    "sync_interval_minutes": 10,
                    "sync_staleness_multiplier": 1.5
                }
            }
        }
    
    def get_storage_config(self) -> Dict[str, Any]:
        """Get storage configuration"""
        config = self.load_config()
        return config.get("storage", self._get_default_config()["storage"])
    
    def get_sync_provider_config(self, provider_name: str) -> Optional[Dict[str, Any]]:
        """Get sync provider configuration"""
        config = self.load_config()
        providers = config.get("sync_providers", {})
        return providers.get(provider_name)