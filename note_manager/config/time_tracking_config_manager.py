import json
import shutil
from datetime import time
from pathlib import Path
from typing import Dict, Any

from .path_manager import PathManager
from ..models.time_entry import TimeWindow


class TimeTrackingConfigManager:
    """Manages time tracking configuration"""

    def __init__(self, path_manager: PathManager):
        """Initialize with path manager"""
        self.path_manager = path_manager
        self._ensure_config_exists()

    def _ensure_config_exists(self) -> None:
        """Ensure user config file exists, create from sample if not"""
        config_file = self.path_manager.get_app_dir() / 'time_tracking.json'

        if not config_file.exists():
            # Try to copy from config-examples
            sample_config = Path(__file__).parent.parent.parent / 'config-examples' / 'time_tracking.json'

            if sample_config.exists():
                shutil.copy(sample_config, config_file)
            else:
                raise FileNotFoundError(
                    f"Time tracking configuration not found. "
                    f"Please create {config_file} or ensure {sample_config} exists."
                )

    def load_config(self) -> Dict[str, Any]:
        """Load time tracking configuration"""
        config_file = self.path_manager.get_app_dir() / 'time_tracking.json'

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            raise RuntimeError(f"Could not load time tracking config from {config_file}: {e}")
    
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
        return config["storage_backend"]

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