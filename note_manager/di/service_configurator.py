from .container import DIContainer
from ..config.path_manager import PathManager
from ..config.app_config_manager import AppConfigManager
from ..config.sync_state_manager import SyncStateManager
from ..config.daemon_state_manager import DaemonStateManager
from ..storage.base import StorageBackend
from ..storage.json_storage import JsonStorageBackend
from ..core.note_manager import NoteManager
from ..core.sync_manager import SyncManager
from ..sync.telegram_sync import TelegramSyncProvider
from ..backup.backup_manager import BackupManager
from ..backup.local_backup import LocalFileBackupProvider
from ..core.review_engine import ReviewEngine
from ..core.line_processor import LineProcessor
from ..todo.base import TodoProvider
from ..todo.todo_factory import TodoFactory
from ..formatting.output_formatter import OutputFormatter
from ..daemon.sync_daemon import SyncDaemon
from ..cli.note_cli import NoteCLI
from ..cli.daemon_cli import DaemonCLI
from ..plugins.command_system import PluginManager
from ..plugins.time_plugin import TimeTrackingPlugin
from ..services.time_tracking_service import TimeTrackingService
from ..storage.sqlite_time_storage import SqliteTimeStorage
from ..config.time_tracking_config_manager import TimeTrackingConfigManager


class ServiceConfigurator:
    """Configures and registers all services in the DI container"""
    
    @staticmethod
    def configure_services(container: DIContainer) -> None:
        """Register all services in the container"""
        
        # Register core infrastructure as singletons
        container.register_singleton(PathManager, PathManager)
        container.register_singleton(AppConfigManager, AppConfigManager)
        container.register_singleton(SyncStateManager, SyncStateManager)
        container.register_singleton(DaemonStateManager, DaemonStateManager)
        
        # Register storage as singleton - map interface to implementation
        container.register_factory(StorageBackend, 
            lambda: ServiceConfigurator._create_storage(container))
        container.register_factory(JsonStorageBackend, 
            lambda: ServiceConfigurator._create_storage(container))
        
        # Register core business services as singletons
        container.register_singleton(NoteManager, NoteManager)
        container.register_singleton(SyncManager, SyncManager)
        container.register_singleton(BackupManager, BackupManager)
        container.register_singleton(OutputFormatter, OutputFormatter)
        
        # Register review components as singletons
        container.register_singleton(LineProcessor, LineProcessor)
        container.register_factory(TodoProvider, 
            lambda: ServiceConfigurator._create_todo_provider(container))
        container.register_singleton(ReviewEngine, ReviewEngine)
        
        # Register plugin system
        container.register_factory(PluginManager, 
            lambda: ServiceConfigurator._create_plugin_manager(container))
        
        # Register daemon as singleton
        container.register_singleton(SyncDaemon, SyncDaemon)
        
        # Register CLI services as transient (new instance each time)
        container.register_transient(NoteCLI, NoteCLI)
        container.register_transient(DaemonCLI, DaemonCLI)
    
    @staticmethod
    def _create_storage(container: DIContainer) -> JsonStorageBackend:
        """Factory method to create storage with proper configuration"""
        app_config_manager = container.get(AppConfigManager)
        storage_config = app_config_manager.get_storage_config()
        file_path = storage_config.get('file_path')
        return JsonStorageBackend(file_path)
    
    @staticmethod
    def _create_todo_provider(container: DIContainer) -> TodoProvider:
        """Factory method to create todo provider based on configuration"""
        app_config_manager = container.get(AppConfigManager)
        config = app_config_manager.load_config()
        return TodoFactory.create_provider(config)
    
    @staticmethod
    def configure_sync_providers(container: DIContainer) -> None:
        """Configure sync providers based on application configuration"""
        app_config_manager = container.get(AppConfigManager)
        sync_manager = container.get(SyncManager)
        
        # Register Telegram provider if configured
        telegram_config = app_config_manager.get_sync_provider_config('telegram')
        if telegram_config and telegram_config.get('enabled'):
            bot_token = telegram_config.get('bot_token')
            allowed_user_id = telegram_config.get('allowed_user_id')
            
            if bot_token and allowed_user_id:
                telegram_provider = TelegramSyncProvider(bot_token, allowed_user_id)
                sync_manager.register_provider('telegram', telegram_provider)
    
    @staticmethod
    def configure_backup_providers(container: DIContainer) -> None:
        """Configure backup providers"""
        backup_manager = container.get(BackupManager)
        path_manager = container.get(PathManager)
        
        # Register local file backup provider
        local_provider = LocalFileBackupProvider(path_manager)
        backup_manager.register_provider('local', local_provider)
    
    @staticmethod
    def _create_plugin_manager(container: DIContainer) -> PluginManager:
        """Factory method to create plugin manager with registered plugins"""
        plugin_manager = PluginManager()

        # Register time tracking plugin
        path_manager = container.get(PathManager)
        config_manager = TimeTrackingConfigManager(path_manager)
        storage = SqliteTimeStorage(path_manager)
        window = config_manager.get_time_window()
        service = TimeTrackingService(storage, window)
        time_plugin = TimeTrackingPlugin(service)

        plugin_manager.register_plugin(time_plugin)

        # Set as singleton instance for use in Note model
        PluginManager.set_instance(plugin_manager)

        return plugin_manager
    
    @staticmethod
    def create_configured_container() -> DIContainer:
        """Create a fully configured DI container"""
        container = DIContainer()
        ServiceConfigurator.configure_services(container)
        ServiceConfigurator.configure_sync_providers(container)
        ServiceConfigurator.configure_backup_providers(container)
        return container