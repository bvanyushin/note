from pathlib import Path


class PathManager:
    """Manages application file paths and directories"""
    
    def __init__(self, app_dir_name: str = ".note-app-files"):
        self.app_dir = Path.home() / app_dir_name
        self.app_dir.mkdir(exist_ok=True)  # Create directory if it doesn't exist
    
    @property
    def config_file(self) -> Path:
        """Path to main configuration file"""
        return self.app_dir / "notes-config.json"
    
    @property
    def sync_state_file(self) -> Path:
        """Path to sync state file"""
        return self.app_dir / "notes-sync-state.json"
    
    @property
    def daemon_state_file(self) -> Path:
        """Path to daemon state file"""
        return self.app_dir / "notes-daemon-state.json"
    
    @property
    def default_notes_file(self) -> Path:
        """Path to default notes storage file"""
        return self.app_dir / "notes.json"
    
    def get_app_dir(self) -> Path:
        """Get application directory path"""
        return self.app_dir