from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime


@dataclass
class BackupInfo:
    """Information about a backup"""
    id: str
    name: str
    created_at: datetime
    size_bytes: int
    provider: str
    metadata: dict = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass 
class BackupResult:
    """Result of a backup operation"""
    success: bool
    backup_info: Optional[BackupInfo] = None
    error: Optional[str] = None
    message: Optional[str] = None


@dataclass
class RestoreResult:
    """Result of a restore operation"""
    success: bool
    restored_files: List[str] = None
    error: Optional[str] = None
    message: Optional[str] = None
    
    def __post_init__(self):
        if self.restored_files is None:
            self.restored_files = []


class BackupProvider(ABC):
    """Abstract base class for backup providers"""
    
    @abstractmethod
    def get_name(self) -> str:
        """Get provider name"""
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider is properly configured"""
        pass
    
    @abstractmethod
    def create_backup(self, source_path: str, notes_count: int) -> BackupResult:
        """Create a backup of the source path"""
        pass
    
    @abstractmethod
    def list_backups(self) -> List[BackupInfo]:
        """List available backups"""
        pass
    
    @abstractmethod
    def restore_backup(self, backup_id: str, target_path: str, confirm_callback=None) -> RestoreResult:
        """Restore a backup to target path"""
        pass
    
    @abstractmethod
    def delete_backup(self, backup_id: str) -> bool:
        """Delete a backup"""
        pass
    
    def get_backup_by_id(self, backup_id: str) -> Optional[BackupInfo]:
        """Get backup info by ID"""
        backups = self.list_backups()
        for backup in backups:
            if backup.id == backup_id:
                return backup
        return None