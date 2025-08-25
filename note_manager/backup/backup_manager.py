import json
from pathlib import Path
from typing import Dict, List, Optional

from .base import BackupProvider, BackupInfo, BackupResult, RestoreResult
from ..config.app_config_manager import AppConfigManager
from ..config.path_manager import PathManager


class BackupManager:
    """Manages multiple backup providers"""
    
    def __init__(self, app_config_manager: AppConfigManager, path_manager: PathManager):
        self.app_config_manager = app_config_manager
        self.path_manager = path_manager
        self.providers: Dict[str, BackupProvider] = {}
        self._default_provider = None
    
    def register_provider(self, name: str, provider: BackupProvider):
        """Register a backup provider"""
        self.providers[name] = provider
        
        # Set first registered provider as default
        if self._default_provider is None:
            self._default_provider = name
    
    def get_providers(self) -> Dict[str, BackupProvider]:
        """Get all registered providers"""
        return self.providers.copy()
    
    def get_provider(self, name: str) -> Optional[BackupProvider]:
        """Get a specific provider"""
        return self.providers.get(name)
    
    def get_default_provider(self) -> Optional[BackupProvider]:
        """Get the default provider"""
        if self._default_provider and self._default_provider in self.providers:
            return self.providers[self._default_provider]
        return None
    
    def set_default_provider(self, name: str) -> bool:
        """Set the default provider"""
        if name in self.providers:
            self._default_provider = name
            return True
        return False
    
    def create_backup(self, provider_name: str = None) -> BackupResult:
        """Create a backup using specified or default provider"""
        provider = self._get_provider_for_operation(provider_name)
        if not provider:
            return BackupResult(
                success=False,
                error=f"Provider '{provider_name or 'default'}' not available"
            )
        
        if not provider.is_configured():
            return BackupResult(
                success=False,
                error=f"Provider '{provider.get_name()}' is not configured"
            )
        
        # Count notes for metadata
        notes_count = self._count_notes()
        app_dir = self.path_manager.get_app_dir()
        
        return provider.create_backup(str(app_dir), notes_count)
    
    def list_backups(self, provider_name: str = None) -> List[BackupInfo]:
        """List backups from specified or all providers"""
        if provider_name:
            provider = self.get_provider(provider_name)
            if provider and provider.is_configured():
                return provider.list_backups()
            return []
        
        # List from all providers
        all_backups = []
        for provider in self.providers.values():
            if provider.is_configured():
                all_backups.extend(provider.list_backups())
        
        # Sort by creation time, newest first
        return sorted(all_backups, key=lambda x: x.created_at, reverse=True)
    
    def restore_backup(self, backup_id: str, provider_name: str = None, confirm_callback=None) -> RestoreResult:
        """Restore a backup"""
        # If no provider specified, find which provider has this backup
        if not provider_name:
            for name, provider in self.providers.items():
                if provider.is_configured() and provider.get_backup_by_id(backup_id):
                    provider_name = name
                    break
        
        if not provider_name:
            return RestoreResult(
                success=False,
                error=f"Backup '{backup_id}' not found in any provider"
            )
        
        provider = self.get_provider(provider_name)
        if not provider or not provider.is_configured():
            return RestoreResult(
                success=False,
                error=f"Provider '{provider_name}' not available"
            )
        
        app_dir = self.path_manager.get_app_dir()
        return provider.restore_backup(backup_id, str(app_dir), confirm_callback)
    
    def get_most_recent_backup(self, provider_name: str = None) -> Optional[BackupInfo]:
        """Get the most recent backup"""
        backups = self.list_backups(provider_name)
        if backups:
            return backups[0]  # Already sorted by newest first
        return None
    
    def delete_backup(self, backup_id: str, provider_name: str = None) -> bool:
        """Delete a backup"""
        # If no provider specified, find which provider has this backup
        if not provider_name:
            for name, provider in self.providers.items():
                if provider.is_configured() and provider.get_backup_by_id(backup_id):
                    return provider.delete_backup(backup_id)
            return False
        
        provider = self.get_provider(provider_name)
        if provider and provider.is_configured():
            return provider.delete_backup(backup_id)
        return False
    
    def get_backup_providers_status(self) -> Dict[str, Dict]:
        """Get status of all backup providers"""
        status = {}
        for name, provider in self.providers.items():
            status[name] = {
                'name': provider.get_name(),
                'configured': provider.is_configured(),
                'is_default': name == self._default_provider,
                'backup_count': len(provider.list_backups()) if provider.is_configured() else 0
            }
        return status
    
    def _get_provider_for_operation(self, provider_name: str = None) -> Optional[BackupProvider]:
        """Get provider for operation (specified or default)"""
        if provider_name:
            return self.get_provider(provider_name)
        return self.get_default_provider()
    
    def _count_notes(self) -> int:
        """Count notes for backup metadata"""
        try:
            notes_file = self.path_manager.get_app_dir() / "notes.json"
            if notes_file.exists():
                with open(notes_file, 'r') as f:
                    notes = json.load(f)
                return len(notes)
        except Exception:
            pass
        return 0