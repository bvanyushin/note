import json
from typing import Dict, Any, Optional

from .path_manager import PathManager


class AppConfigManager:
    """Manages main application configuration"""
    
    def __init__(self, path_manager: PathManager):
        self.path_manager = path_manager
    
    def load_config(self) -> Dict[str, Any]:
        """Load main application configuration"""
        config_file = self.path_manager.config_file
        
        if not config_file.exists():
            return self._get_default_config()
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load config from {config_file}: {e}")
            return self._get_default_config()
    
    def save_config(self, config: Dict[str, Any]) -> None:
        """Save main application configuration"""
        config_file = self.path_manager.config_file
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving config: {e}")
    
    def get_storage_config(self) -> Dict[str, Any]:
        """Get storage configuration section"""
        config = self.load_config()
        return config.get("storage", self._get_default_config()["storage"])
    
    def get_sync_provider_config(self, provider_name: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific sync provider"""
        config = self.load_config()
        providers = config.get("sync_providers", {})
        return providers.get(provider_name)
    
    def get_all_sync_providers_config(self) -> Dict[str, Any]:
        """Get all sync providers configuration"""
        config = self.load_config()
        return config.get("sync_providers", {})
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default application configuration"""
        return {
            "storage": {
                "type": "json",
                "file_path": str(self.path_manager.default_notes_file)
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