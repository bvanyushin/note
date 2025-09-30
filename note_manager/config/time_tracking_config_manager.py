import json
from datetime import time
from typing import Dict, Any

from .path_manager import PathManager
from ..models.time_entry import TimeWindow


class TimeTrackingConfigManager:
    """Manages time tracking configuration"""
    
    DEFAULT_CONFIG = {
        "tracking_window": {
            "start_hour": 8,
            "start_minute": 0,
            "end_hour": 0,  # 0 = midnight
            "end_minute": 0
        },
        "default_activity_duration_minutes": 30,
        "storage_backend": "sqlite"
    }
    
    def __init__(self, path_manager: PathManager):
        """Initialize with path manager"""
        self.path_manager = path_manager
    
    def load_config(self) -> Dict[str, Any]:
        """Load time tracking configuration"""
        config_file = self.path_manager.get_app_dir() / 'time_tracking.json'
        
        if not config_file.exists():
            return self._get_default_config()
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Ensure all required keys exist
            merged_config = self._get_default_config()
            merged_config.update(config)
            return merged_config
            
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load time tracking config from {config_file}: {e}")
            return self._get_default_config()
    
    def save_config(self, config: Dict[str, Any]) -> None:
        """Save time tracking configuration"""
        config_file = self.path_manager.get_app_dir() / 'time_tracking.json'
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving time tracking config: {e}")
    
    def get_time_window(self) -> TimeWindow:
        """Get configured time window"""
        config = self.load_config()
        window_config = config["tracking_window"]
        
        start_time = time(
            hour=window_config["start_hour"],
            minute=window_config["start_minute"]
        )
        
        end_time = time(
            hour=window_config["end_hour"],
            minute=window_config["end_minute"]
        )
        
        return TimeWindow(start_time=start_time, end_time=end_time)
    
    def get_storage_backend(self) -> str:
        """Get configured storage backend"""
        config = self.load_config()
        return config.get("storage_backend", "json")
    
    def get_default_duration(self) -> int:
        """Get default activity duration in minutes"""
        config = self.load_config()
        return config.get("default_activity_duration_minutes", 30)
    
    def update_time_window(self, start_hour: int, start_minute: int = 0, 
                          end_hour: int = 0, end_minute: int = 0) -> None:
        """Update time window configuration"""
        config = self.load_config()
        config["tracking_window"] = {
            "start_hour": start_hour,
            "start_minute": start_minute,
            "end_hour": end_hour,
            "end_minute": end_minute
        }
        self.save_config(config)
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return self.DEFAULT_CONFIG.copy()