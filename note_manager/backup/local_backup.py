import tarfile
import shutil
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .base import BackupProvider, BackupInfo, BackupResult, RestoreResult
from ..config.path_manager import PathManager


class LocalFileBackupProvider(BackupProvider):
    """Local file system backup provider"""
    
    def __init__(self, path_manager: PathManager):
        self.path_manager = path_manager
        self.app_dir = path_manager.get_app_dir()
    
    def get_name(self) -> str:
        return "local_file"
    
    def is_configured(self) -> bool:
        """Local file backup is always available"""
        return True
    
    def create_backup(self, source_path: str, notes_count: int) -> BackupResult:
        """Create a local tar.gz backup"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"notes_backup_{timestamp}.tar.gz"
            backup_path = self.app_dir / backup_filename
            
            # Create tar.gz backup excluding other backup files
            with tarfile.open(backup_path, 'w:gz') as tar:
                tar.add(source_path, arcname='.note-app-files',
                       filter=lambda tarinfo: None if tarinfo.name.endswith('.tar.gz') else tarinfo)
            
            # Create backup info
            backup_info = BackupInfo(
                id=backup_filename,
                name=backup_filename,
                created_at=datetime.now(),
                size_bytes=backup_path.stat().st_size,
                provider=self.get_name(),
                metadata={'notes_count': notes_count, 'type': 'manual'}
            )
            
            return BackupResult(
                success=True,
                backup_info=backup_info,
                message=f"Backup created: {backup_filename}"
            )
            
        except Exception as e:
            return BackupResult(
                success=False,
                error=str(e),
                message="Failed to create backup"
            )
    
    def list_backups(self) -> List[BackupInfo]:
        """List all local backup files"""
        backups = []
        
        # Find manual backup files
        for backup_file in self.app_dir.glob("notes_backup_*.tar.gz"):
            backups.append(self._create_backup_info(backup_file, 'manual'))
        
        # Find safety backup files  
        for backup_file in self.app_dir.glob("pre_restore_backup_*.tar.gz"):
            backups.append(self._create_backup_info(backup_file, 'safety'))
        
        # Sort by creation time, newest first
        return sorted(backups, key=lambda x: x.created_at, reverse=True)
    
    def restore_backup(self, backup_id: str, target_path: str, confirm_callback=None) -> RestoreResult:
        """Restore from local backup file"""
        try:
            backup_path = self.app_dir / backup_id
            
            if not backup_path.exists():
                return RestoreResult(
                    success=False,
                    error=f"Backup file not found: {backup_id}"
                )
            
            # Confirm restore if callback provided
            if confirm_callback:
                backup_info = self.get_backup_by_id(backup_id)
                if not confirm_callback(backup_info):
                    return RestoreResult(
                        success=False,
                        message="Restore cancelled by user"
                    )
            
            # Create safety backup first
            safety_result = self._create_safety_backup(target_path)
            if not safety_result.success:
                return RestoreResult(
                    success=False,
                    error=f"Failed to create safety backup: {safety_result.error}"
                )
            
            # Extract to temporary location
            temp_dir = self.app_dir / f"temp_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            temp_dir.mkdir()
            
            try:
                with tarfile.open(backup_path, 'r:gz') as tar:
                    tar.extractall(temp_dir)
                
                # Move files from temp to target (excluding backup files)
                restored_files = []
                restored_dir = temp_dir / '.note-app-files'
                
                if restored_dir.exists():
                    for item in restored_dir.iterdir():
                        if not item.name.endswith('.tar.gz'):
                            dest = Path(target_path) / item.name
                            
                            # Remove existing file/directory
                            if dest.exists():
                                if dest.is_file():
                                    dest.unlink()
                                else:
                                    shutil.rmtree(dest)
                            
                            # Move restored item
                            shutil.move(str(item), str(dest))
                            restored_files.append(item.name)
                
                return RestoreResult(
                    success=True,
                    restored_files=restored_files,
                    message=f"Restore completed. Safety backup: {safety_result.backup_info.name}"
                )
                
            finally:
                # Cleanup temp directory
                if temp_dir.exists():
                    shutil.rmtree(temp_dir)
                    
        except Exception as e:
            return RestoreResult(
                success=False,
                error=str(e)
            )
    
    def delete_backup(self, backup_id: str) -> bool:
        """Delete a backup file"""
        try:
            backup_path = self.app_dir / backup_id
            if backup_path.exists():
                backup_path.unlink()
                return True
            return False
        except Exception:
            return False
    
    def _create_backup_info(self, backup_path: Path, backup_type: str) -> BackupInfo:
        """Create BackupInfo from file path"""
        stat = backup_path.stat()
        return BackupInfo(
            id=backup_path.name,
            name=backup_path.name,
            created_at=datetime.fromtimestamp(stat.st_mtime),
            size_bytes=stat.st_size,
            provider=self.get_name(),
            metadata={'type': backup_type}
        )
    
    def _create_safety_backup(self, source_path: str) -> BackupResult:
        """Create a safety backup before restore"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safety_filename = f"pre_restore_backup_{timestamp}.tar.gz"
        safety_path = self.app_dir / safety_filename
        
        try:
            with tarfile.open(safety_path, 'w:gz') as tar:
                tar.add(source_path, arcname='.note-app-files',
                       filter=lambda tarinfo: None if tarinfo.name.endswith('.tar.gz') else tarinfo)
            
            backup_info = BackupInfo(
                id=safety_filename,
                name=safety_filename,
                created_at=datetime.now(),
                size_bytes=safety_path.stat().st_size,
                provider=self.get_name(),
                metadata={'type': 'safety'}
            )
            
            return BackupResult(success=True, backup_info=backup_info)
            
        except Exception as e:
            return BackupResult(success=False, error=str(e))