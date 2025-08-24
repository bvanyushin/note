from datetime import datetime, timedelta
from typing import Dict, List

from .note_manager import NoteManager
from ..config.app_config_manager import AppConfigManager
from ..config.sync_state_manager import SyncStateManager
from ..sync.base import SyncProvider, SyncResult


class SyncManager:
    """Manages multiple sync providers"""
    
    def __init__(self, note_manager: NoteManager, app_config_manager: AppConfigManager, sync_state_manager: SyncStateManager):
        self.note_manager = note_manager
        self.app_config_manager = app_config_manager
        self.sync_state_manager = sync_state_manager
        self.providers: Dict[str, SyncProvider] = {}
    
    def register_provider(self, name: str, provider: SyncProvider) -> None:
        """Register a sync provider"""
        self.providers[name] = provider
        
        # Set config manager references for providers that need them
        if hasattr(provider, 'app_config_manager'):
            provider.app_config_manager = self.app_config_manager
        if hasattr(provider, 'sync_state_manager'):
            provider.sync_state_manager = self.sync_state_manager
    
    def sync_all_providers(self) -> Dict[str, SyncResult]:
        """Sync all enabled providers"""
        results = {}
        config = self.app_config_manager.load_config()
        sync_providers = config.get("sync_providers", {})
        
        for provider_name, provider_config in sync_providers.items():
            if provider_config.get("enabled", False) and provider_name in self.providers:
                results[provider_name] = self.sync_provider(provider_name)
        
        return results
    
    def sync_provider(self, name: str) -> SyncResult:
        """Sync specific provider"""
        if name not in self.providers:
            return SyncResult([], [], [], [], f"Provider '{name}' not registered")
        
        provider = self.providers[name]
        
        if not provider.is_configured():
            return SyncResult([], [], [], [], f"Provider '{name}' not configured")
        
        try:
            sync_result = provider.sync_incoming()
            
            for note in sync_result.new_notes:
                self.note_manager.add_note(
                    content=note.content,
                    note_type=note.type,
                    timestamp=note.timestamp
                )
            
            sync_state = self.sync_state_manager.load_sync_state()
            if name not in sync_state:
                sync_state[name] = {}
            
            sync_state[name]['last_sync_time'] = datetime.now().isoformat()
            sync_state[name]['last_error'] = sync_result.error
            sync_state[name]['consecutive_failures'] = 0 if not sync_result.error else sync_state[name].get('consecutive_failures', 0) + 1
            
            # Clean up stale message IDs and only keep genuinely old ones
            existing_old_ids = set(sync_state[name].get('undeleted_message_ids', []))
            new_old_ids = set(sync_result.old_message_ids)
            
            # Remove any old IDs that are no longer being reported (likely fixed)
            sync_state[name]['undeleted_message_ids'] = list(new_old_ids)
            sync_state[name]['unauthorized_access_detected'] = sync_result.unauthorized_attempts
            
            self.sync_state_manager.save_sync_state(sync_state)
            
            return sync_result
            
        except Exception as e:
            error_result = SyncResult([], [], [], [], str(e))
            
            sync_state = self.sync_state_manager.load_sync_state()
            if name not in sync_state:
                sync_state[name] = {}
            sync_state[name]['last_error'] = str(e)
            sync_state[name]['consecutive_failures'] = sync_state[name].get('consecutive_failures', 0) + 1
            self.sync_state_manager.save_sync_state(sync_state)
            
            return error_result
    
    def get_sync_warnings(self) -> List[str]:
        """Get sync warnings for display"""
        warnings = []
        config = self.app_config_manager.load_config()
        sync_state = self.sync_state_manager.load_sync_state()
        sync_providers = config.get("sync_providers", {})
        
        for provider_name, provider_config in sync_providers.items():
            if not provider_config.get("enabled", False):
                continue
            
            provider_state = sync_state.get(provider_name, {})
            
            last_sync = provider_state.get('last_sync_time')
            if last_sync:
                last_sync_dt = datetime.fromisoformat(last_sync)
                interval_minutes = provider_config.get('sync_interval_minutes', 10)
                multiplier = provider_config.get('sync_staleness_multiplier', 1.5)
                staleness_threshold = timedelta(minutes=interval_minutes * multiplier)
                
                if datetime.now() - last_sync_dt > staleness_threshold:
                    warnings.append(f"⚠️  {provider_name.title()} sync stale (last: {last_sync_dt.strftime('%H:%M')})")
            
            if provider_state.get('last_error'):
                failures = provider_state.get('consecutive_failures', 0)
                warnings.append(f"❌ {provider_name.title()} sync failing ({failures} attempts)")
            
            undeleted_ids = provider_state.get('undeleted_message_ids', [])
            if undeleted_ids:
                warnings.append(f"🗑️  {provider_name.title()} has {len(undeleted_ids)} old messages (>48h)")
            
            unauthorized = provider_state.get('unauthorized_access_detected', [])
            if unauthorized:
                count = len(unauthorized)
                latest = unauthorized[-1] if unauthorized else {}
                user_id = latest.get('user_id', 'unknown')
                warnings.append(f"🔒 {provider_name.title()} unauthorized access: {count} attempts from user ID {user_id}")
        
        return warnings