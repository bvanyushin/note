#!/usr/bin/env python3
"""
Test script for plugin-aware help system and time tracking commands
Uses isolated test environment - does NOT touch production data
"""

import tempfile
import shutil
import os
from pathlib import Path

def test_plugin_help_system():
    """Test the plugin-aware help system in isolation"""
    print("=== Testing Plugin-Aware Help System ===\n")
    
    # Create isolated test environment
    test_dir = tempfile.mkdtemp(prefix="note_test_")
    print(f"Using isolated test directory: {test_dir}")
    
    try:
        # Set environment variable to override config location
        old_home = os.environ.get('HOME')
        fake_home = test_dir
        os.environ['HOME'] = fake_home
        
        # Create fake app directory
        app_dir = Path(fake_home) / ".note-app-files"
        app_dir.mkdir(parents=True, exist_ok=True)
        
        # Create minimal config
        config_file = app_dir / "notes-config.json"
        config_file.write_text('{"storage": {"file_path": null}}')
        
        # Import after setting environment
        from note_manager.di.service_configurator import ServiceConfigurator
        from note_manager.cli.note_cli import NoteCLI
        from note_manager.cli.time_tracking_cli import TimeTrackingCLI
        
        print("1. Testing help command with plugins...")
        container = ServiceConfigurator.create_configured_container()
        cli = container.get(NoteCLI)
        
        # Test help command (should include time tracking section)
        print("Help output:")
        print("-" * 50)
        cli.show_help()
        print("-" * 50)
        
        print("\n2. Testing isolated time tracking...")
        
        # Get components for isolated testing
        from note_manager.config.path_manager import PathManager
        from note_manager.config.time_tracking_config_manager import TimeTrackingConfigManager
        from note_manager.storage.sqlite_time_storage import SqliteTimeStorage
        from note_manager.services.time_tracking_service import TimeTrackingService
        
        path_manager = PathManager()
        config_manager = TimeTrackingConfigManager(path_manager)
        storage = SqliteTimeStorage(path_manager)
        window = config_manager.get_time_window()
        service = TimeTrackingService(storage, window)
        time_cli = TimeTrackingCLI(service)
        
        # Test time tracking commands in isolation
        print("Testing track today (should be empty):")
        result = time_cli.handle_track_command(['today'])
        print(f"Result: {result}")
        
        print("\nTesting track 'test activity':")
        result = time_cli.handle_track_command(['"test activity"'])
        print(f"Result: {result}")
        
        print("\nTesting track today again (should show activity):")
        result = time_cli.handle_track_command(['today'])
        print(f"Result: {result}")
        
        print("\nTesting CSV export:")
        result = time_cli.handle_track_command(['export', 'csv'])
        print(f"Export result preview: {result[:200]}...")
        
        print("\n3. Testing plugin registration...")
        from note_manager.plugins.command_system import PluginManager
        plugin_manager = container.get(PluginManager)
        print(f"Registered plugins: {len(plugin_manager.plugins)}")
        print(f"Help sections: {list(plugin_manager.help_sections.keys())}")
        
        print("\n✅ All isolated tests completed successfully!")
        print(f"Test database location: {path_manager.get_app_dir() / 'time_tracking.db'}")
        
    finally:
        # Restore original environment
        if old_home:
            os.environ['HOME'] = old_home
        else:
            os.environ.pop('HOME', None)
        
        # Clean up test directory
        shutil.rmtree(test_dir)
        print(f"\nCleaned up test directory: {test_dir}")

if __name__ == "__main__":
    test_plugin_help_system()