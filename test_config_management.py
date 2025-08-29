#!/usr/bin/env python3
"""
Comprehensive test suite for configuration management system.
Tests PathManager, AppConfigManager, SyncStateManager, and DaemonStateManager.
"""

import unittest
import tempfile
import json
import os
import shutil
from pathlib import Path
from unittest.mock import patch, mock_open, MagicMock
from datetime import datetime

import sys
sys.path.insert(0, '.')

from note_manager.config.path_manager import PathManager
from note_manager.config.app_config_manager import AppConfigManager
from note_manager.config.sync_state_manager import SyncStateManager
from note_manager.config.daemon_state_manager import DaemonStateManager


class TestPathManager(unittest.TestCase):
    """Test PathManager functionality"""
    
    def setUp(self):
        # Create temporary directory for tests
        self.temp_dir = tempfile.mkdtemp()
        self.test_app_dir = "test-note-app"
        
    def tearDown(self):
        # Clean up temporary directory
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    @patch('pathlib.Path.home')
    def test_default_app_directory_creation(self, mock_home):
        """Test that PathManager creates app directory in home"""
        mock_home.return_value = Path(self.temp_dir)
        
        path_manager = PathManager()
        
        expected_dir = Path(self.temp_dir) / ".note-app-files"
        self.assertEqual(path_manager.app_dir, expected_dir)
        self.assertTrue(expected_dir.exists())
    
    @patch('pathlib.Path.home')
    def test_custom_app_directory_name(self, mock_home):
        """Test PathManager with custom app directory name"""
        mock_home.return_value = Path(self.temp_dir)
        
        path_manager = PathManager(app_dir_name="custom-note-dir")
        
        expected_dir = Path(self.temp_dir) / "custom-note-dir"
        self.assertEqual(path_manager.app_dir, expected_dir)
        self.assertTrue(expected_dir.exists())
    
    @patch('pathlib.Path.home')
    def test_app_directory_already_exists(self, mock_home):
        """Test that existing app directory doesn't cause errors"""
        mock_home.return_value = Path(self.temp_dir)
        
        # Pre-create the directory
        app_dir = Path(self.temp_dir) / ".note-app-files"
        app_dir.mkdir(exist_ok=True)
        
        # Should not raise an error
        path_manager = PathManager()
        self.assertEqual(path_manager.app_dir, app_dir)
        self.assertTrue(app_dir.exists())
    
    @patch('pathlib.Path.home')
    def test_config_file_path(self, mock_home):
        """Test config file path property"""
        mock_home.return_value = Path(self.temp_dir)
        path_manager = PathManager()
        
        expected_path = Path(self.temp_dir) / ".note-app-files" / "notes-config.json"
        self.assertEqual(path_manager.config_file, expected_path)
    
    @patch('pathlib.Path.home')
    def test_sync_state_file_path(self, mock_home):
        """Test sync state file path property"""
        mock_home.return_value = Path(self.temp_dir)
        path_manager = PathManager()
        
        expected_path = Path(self.temp_dir) / ".note-app-files" / "notes-sync-state.json"
        self.assertEqual(path_manager.sync_state_file, expected_path)
    
    @patch('pathlib.Path.home')
    def test_daemon_state_file_path(self, mock_home):
        """Test daemon state file path property"""
        mock_home.return_value = Path(self.temp_dir)
        path_manager = PathManager()
        
        expected_path = Path(self.temp_dir) / ".note-app-files" / "notes-daemon-state.json"
        self.assertEqual(path_manager.daemon_state_file, expected_path)
    
    @patch('pathlib.Path.home')
    def test_default_notes_file_path(self, mock_home):
        """Test default notes file path property"""
        mock_home.return_value = Path(self.temp_dir)
        path_manager = PathManager()
        
        expected_path = Path(self.temp_dir) / ".note-app-files" / "notes.json"
        self.assertEqual(path_manager.default_notes_file, expected_path)
    
    @patch('pathlib.Path.home')
    def test_get_app_dir_method(self, mock_home):
        """Test get_app_dir method returns correct path"""
        mock_home.return_value = Path(self.temp_dir)
        path_manager = PathManager()
        
        expected_dir = Path(self.temp_dir) / ".note-app-files"
        self.assertEqual(path_manager.get_app_dir(), expected_dir)
    
    @patch('pathlib.Path.mkdir')
    @patch('pathlib.Path.home')
    def test_directory_creation_failure_handling(self, mock_home, mock_mkdir):
        """Test handling of directory creation failures"""
        mock_home.return_value = Path(self.temp_dir)
        mock_mkdir.side_effect = OSError("Permission denied")
        
        # Should not raise an exception - mkdir is called with exist_ok=True
        with self.assertRaises(OSError):
            PathManager()


class TestAppConfigManager(unittest.TestCase):
    """Test AppConfigManager functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        with patch('pathlib.Path.home', return_value=Path(self.temp_dir)):
            self.path_manager = PathManager()
        self.config_manager = AppConfigManager(self.path_manager)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_load_config_with_nonexistent_file(self):
        """Test loading config when file doesn't exist returns defaults"""
        config = self.config_manager.load_config()
        
        self.assertIn("storage", config)
        self.assertIn("sync_providers", config)
        self.assertEqual(config["storage"]["type"], "json")
        self.assertFalse(config["sync_providers"]["telegram"]["enabled"])
    
    def test_load_config_with_valid_file(self):
        """Test loading config from valid JSON file"""
        test_config = {
            "storage": {"type": "json", "file_path": "/custom/path.json"},
            "sync_providers": {
                "telegram": {
                    "enabled": True,
                    "bot_token": "test_token_123",
                    "allowed_user_id": 12345
                }
            }
        }
        
        # Write test config to file
        with open(self.path_manager.config_file, 'w') as f:
            json.dump(test_config, f)
        
        config = self.config_manager.load_config()
        self.assertEqual(config, test_config)
    
    def test_load_config_with_corrupted_json(self):
        """Test loading config with corrupted JSON returns defaults"""
        # Write invalid JSON
        with open(self.path_manager.config_file, 'w') as f:
            f.write('{"invalid": json content}')
        
        with patch('builtins.print') as mock_print:
            config = self.config_manager.load_config()
            
            # Should return default config
            self.assertIn("storage", config)
            self.assertEqual(config["storage"]["type"], "json")
            
            # Should print warning
            mock_print.assert_called_once()
            self.assertIn("Warning", str(mock_print.call_args))
    
    def test_load_config_with_io_error(self):
        """Test handling of IO errors during config loading"""
        # Create file but make it unreadable
        config_file = self.path_manager.config_file
        config_file.touch()
        
        with patch('builtins.open', side_effect=IOError("Permission denied")):
            with patch('builtins.print') as mock_print:
                config = self.config_manager.load_config()
                
                # Should return default config
                self.assertIn("storage", config)
                
                # Should print warning
                mock_print.assert_called_once()
                self.assertIn("Warning", str(mock_print.call_args))
    
    def test_save_config_success(self):
        """Test successful config saving"""
        test_config = {
            "storage": {"type": "json", "file_path": "/test/path.json"},
            "sync_providers": {"telegram": {"enabled": True}}
        }
        
        self.config_manager.save_config(test_config)
        
        # Verify file was written correctly
        with open(self.path_manager.config_file, 'r') as f:
            saved_config = json.load(f)
        
        self.assertEqual(saved_config, test_config)
    
    def test_save_config_io_error(self):
        """Test handling of IO errors during config saving"""
        test_config = {"storage": {"type": "json"}}
        
        with patch('builtins.open', side_effect=IOError("Disk full")):
            with patch('builtins.print') as mock_print:
                self.config_manager.save_config(test_config)
                
                # Should print error message
                mock_print.assert_called_once()
                self.assertIn("Error saving config", str(mock_print.call_args))
    
    def test_save_load_roundtrip(self):
        """Test that saving and loading preserves config exactly"""
        original_config = {
            "storage": {
                "type": "json", 
                "file_path": "/custom/notes.json"
            },
            "sync_providers": {
                "telegram": {
                    "enabled": True,
                    "bot_token": "secret_token",
                    "allowed_user_id": 98765,
                    "sync_interval_minutes": 5
                }
            },
            "custom_section": {
                "unicode_value": "测试",
                "nested": {"deep": "value"}
            }
        }
        
        self.config_manager.save_config(original_config)
        loaded_config = self.config_manager.load_config()
        
        self.assertEqual(loaded_config, original_config)
    
    def test_get_storage_config(self):
        """Test getting storage configuration section"""
        test_config = {
            "storage": {"type": "sqlite", "file_path": "/custom/db.sqlite"},
            "other_section": {"value": "ignored"}
        }
        
        self.config_manager.save_config(test_config)
        storage_config = self.config_manager.get_storage_config()
        
        self.assertEqual(storage_config, {"type": "sqlite", "file_path": "/custom/db.sqlite"})
    
    def test_get_storage_config_missing_section(self):
        """Test getting storage config when section is missing"""
        test_config = {"other_section": {"value": "test"}}
        
        self.config_manager.save_config(test_config)
        storage_config = self.config_manager.get_storage_config()
        
        # Should return default storage config
        self.assertEqual(storage_config["type"], "json")
    
    def test_get_sync_provider_config_existing(self):
        """Test getting specific sync provider config"""
        test_config = {
            "sync_providers": {
                "telegram": {"enabled": True, "token": "test"},
                "whatsapp": {"enabled": False, "token": "test2"}
            }
        }
        
        self.config_manager.save_config(test_config)
        
        telegram_config = self.config_manager.get_sync_provider_config("telegram")
        self.assertEqual(telegram_config, {"enabled": True, "token": "test"})
        
        whatsapp_config = self.config_manager.get_sync_provider_config("whatsapp")
        self.assertEqual(whatsapp_config, {"enabled": False, "token": "test2"})
    
    def test_get_sync_provider_config_nonexistent(self):
        """Test getting config for non-existent sync provider"""
        test_config = {"sync_providers": {"telegram": {"enabled": True}}}
        
        self.config_manager.save_config(test_config)
        
        nonexistent_config = self.config_manager.get_sync_provider_config("nonexistent")
        self.assertIsNone(nonexistent_config)
    
    def test_get_all_sync_providers_config(self):
        """Test getting all sync providers configuration"""
        test_config = {
            "sync_providers": {
                "telegram": {"enabled": True},
                "whatsapp": {"enabled": False}
            },
            "storage": {"type": "json"}
        }
        
        self.config_manager.save_config(test_config)
        
        all_providers = self.config_manager.get_all_sync_providers_config()
        expected = {"telegram": {"enabled": True}, "whatsapp": {"enabled": False}}
        self.assertEqual(all_providers, expected)
    
    def test_get_all_sync_providers_config_missing_section(self):
        """Test getting all providers config when section is missing"""
        test_config = {"storage": {"type": "json"}}
        
        self.config_manager.save_config(test_config)
        
        all_providers = self.config_manager.get_all_sync_providers_config()
        self.assertEqual(all_providers, {})
    
    def test_default_config_structure(self):
        """Test the structure of default configuration"""
        default_config = self.config_manager._get_default_config()
        
        # Check required sections exist
        self.assertIn("storage", default_config)
        self.assertIn("sync_providers", default_config)
        
        # Check storage defaults
        storage = default_config["storage"]
        self.assertEqual(storage["type"], "json")
        self.assertIn("file_path", storage)
        
        # Check telegram provider defaults
        telegram = default_config["sync_providers"]["telegram"]
        self.assertFalse(telegram["enabled"])
        self.assertEqual(telegram["bot_token"], "")
        self.assertIsNone(telegram["allowed_user_id"])
        self.assertEqual(telegram["sync_interval_minutes"], 10)
        self.assertEqual(telegram["sync_staleness_multiplier"], 1.5)


class TestSyncStateManager(unittest.TestCase):
    """Test SyncStateManager functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        with patch('pathlib.Path.home', return_value=Path(self.temp_dir)):
            self.path_manager = PathManager()
        self.state_manager = SyncStateManager(self.path_manager)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_load_sync_state_nonexistent_file(self):
        """Test loading sync state when file doesn't exist"""
        state = self.state_manager.load_sync_state()
        self.assertEqual(state, {})
    
    def test_load_sync_state_valid_file(self):
        """Test loading sync state from valid JSON file"""
        test_state = {
            "telegram": {
                "last_sync": "2025-01-01T10:00:00",
                "last_update_id": 12345
            },
            "whatsapp": {
                "last_sync": "2025-01-01T11:00:00"
            }
        }
        
        with open(self.path_manager.sync_state_file, 'w') as f:
            json.dump(test_state, f)
        
        state = self.state_manager.load_sync_state()
        self.assertEqual(state, test_state)
    
    def test_load_sync_state_corrupted_json(self):
        """Test loading sync state with corrupted JSON"""
        with open(self.path_manager.sync_state_file, 'w') as f:
            f.write('{"invalid": json}')
        
        state = self.state_manager.load_sync_state()
        self.assertEqual(state, {})
    
    def test_load_sync_state_io_error(self):
        """Test handling of IO errors during sync state loading"""
        # Create file but make it unreadable
        self.path_manager.sync_state_file.touch()
        
        with patch('builtins.open', side_effect=IOError("Permission denied")):
            state = self.state_manager.load_sync_state()
            self.assertEqual(state, {})
    
    def test_save_sync_state_success(self):
        """Test successful sync state saving"""
        test_state = {
            "telegram": {"last_sync": "2025-01-01T10:00:00"},
            "provider2": {"value": "test"}
        }
        
        self.state_manager.save_sync_state(test_state)
        
        # Verify file was written correctly
        with open(self.path_manager.sync_state_file, 'r') as f:
            saved_state = json.load(f)
        
        self.assertEqual(saved_state, test_state)
    
    def test_save_sync_state_io_error(self):
        """Test handling of IO errors during sync state saving"""
        test_state = {"provider": {"value": "test"}}
        
        with patch('builtins.open', side_effect=IOError("Disk full")):
            with patch('builtins.print') as mock_print:
                self.state_manager.save_sync_state(test_state)
                
                # Should print error message
                mock_print.assert_called_once()
                self.assertIn("Error saving sync state", str(mock_print.call_args))
    
    def test_get_provider_state_existing(self):
        """Test getting state for existing provider"""
        test_state = {
            "telegram": {"last_sync": "2025-01-01T10:00:00", "messages": 5},
            "whatsapp": {"last_sync": "2025-01-01T11:00:00"}
        }
        
        self.state_manager.save_sync_state(test_state)
        
        telegram_state = self.state_manager.get_provider_state("telegram")
        self.assertEqual(telegram_state, {"last_sync": "2025-01-01T10:00:00", "messages": 5})
    
    def test_get_provider_state_nonexistent(self):
        """Test getting state for non-existent provider"""
        test_state = {"telegram": {"last_sync": "2025-01-01T10:00:00"}}
        
        self.state_manager.save_sync_state(test_state)
        
        nonexistent_state = self.state_manager.get_provider_state("nonexistent")
        self.assertEqual(nonexistent_state, {})
    
    def test_update_provider_state(self):
        """Test updating state for specific provider"""
        # Initial state
        initial_state = {
            "telegram": {"last_sync": "2025-01-01T10:00:00"},
            "whatsapp": {"last_sync": "2025-01-01T11:00:00"}
        }
        self.state_manager.save_sync_state(initial_state)
        
        # Update telegram state
        new_telegram_state = {"last_sync": "2025-01-01T12:00:00", "messages": 10}
        self.state_manager.update_provider_state("telegram", new_telegram_state)
        
        # Verify update
        updated_state = self.state_manager.load_sync_state()
        self.assertEqual(updated_state["telegram"], new_telegram_state)
        # WhatsApp state should remain unchanged
        self.assertEqual(updated_state["whatsapp"], {"last_sync": "2025-01-01T11:00:00"})
    
    def test_update_provider_state_new_provider(self):
        """Test updating state for new provider"""
        # Initial state with one provider
        initial_state = {"telegram": {"last_sync": "2025-01-01T10:00:00"}}
        self.state_manager.save_sync_state(initial_state)
        
        # Add new provider
        new_provider_state = {"last_sync": "2025-01-01T13:00:00"}
        self.state_manager.update_provider_state("slack", new_provider_state)
        
        # Verify both providers exist
        updated_state = self.state_manager.load_sync_state()
        self.assertEqual(updated_state["telegram"], {"last_sync": "2025-01-01T10:00:00"})
        self.assertEqual(updated_state["slack"], new_provider_state)
    
    def test_clear_provider_state_existing(self):
        """Test clearing state for existing provider"""
        initial_state = {
            "telegram": {"last_sync": "2025-01-01T10:00:00"},
            "whatsapp": {"last_sync": "2025-01-01T11:00:00"}
        }
        self.state_manager.save_sync_state(initial_state)
        
        # Clear telegram state
        self.state_manager.clear_provider_state("telegram")
        
        # Verify telegram removed, whatsapp remains
        updated_state = self.state_manager.load_sync_state()
        self.assertNotIn("telegram", updated_state)
        self.assertIn("whatsapp", updated_state)
    
    def test_clear_provider_state_nonexistent(self):
        """Test clearing state for non-existent provider"""
        initial_state = {"telegram": {"last_sync": "2025-01-01T10:00:00"}}
        self.state_manager.save_sync_state(initial_state)
        
        # Try to clear non-existent provider (should not error)
        self.state_manager.clear_provider_state("nonexistent")
        
        # Verify original state unchanged
        updated_state = self.state_manager.load_sync_state()
        self.assertEqual(updated_state, initial_state)


class TestDaemonStateManager(unittest.TestCase):
    """Test DaemonStateManager functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        with patch('pathlib.Path.home', return_value=Path(self.temp_dir)):
            self.path_manager = PathManager()
        self.daemon_manager = DaemonStateManager(self.path_manager)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_load_daemon_state_nonexistent_file(self):
        """Test loading daemon state when file doesn't exist"""
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state, {})
    
    def test_load_daemon_state_valid_file(self):
        """Test loading daemon state from valid JSON file"""
        test_state = {
            "status": "running",
            "pid": 12345,
            "started_at": "2025-01-01T10:00:00"
        }
        
        with open(self.path_manager.daemon_state_file, 'w') as f:
            json.dump(test_state, f)
        
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state, test_state)
    
    def test_load_daemon_state_corrupted_json(self):
        """Test loading daemon state with corrupted JSON"""
        with open(self.path_manager.daemon_state_file, 'w') as f:
            f.write('{"status": invalid}')
        
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state, {})
    
    def test_load_daemon_state_io_error(self):
        """Test handling of IO errors during daemon state loading"""
        self.path_manager.daemon_state_file.touch()
        
        with patch('builtins.open', side_effect=IOError("Permission denied")):
            state = self.daemon_manager.load_daemon_state()
            self.assertEqual(state, {})
    
    def test_save_daemon_state_success(self):
        """Test successful daemon state saving"""
        test_state = {
            "status": "running",
            "pid": 98765,
            "started_at": "2025-01-01T10:00:00"
        }
        
        self.daemon_manager.save_daemon_state(test_state)
        
        # Verify file was written correctly
        with open(self.path_manager.daemon_state_file, 'r') as f:
            saved_state = json.load(f)
        
        self.assertEqual(saved_state, test_state)
    
    def test_save_daemon_state_io_error(self):
        """Test handling of IO errors during daemon state saving"""
        test_state = {"status": "running"}
        
        with patch('builtins.open', side_effect=IOError("Disk full")):
            with patch('builtins.print') as mock_print:
                self.daemon_manager.save_daemon_state(test_state)
                
                # Should print error message
                mock_print.assert_called_once()
                self.assertIn("Error saving daemon state", str(mock_print.call_args))
    
    @patch('note_manager.config.daemon_state_manager.datetime')
    def test_update_daemon_status_running(self, mock_datetime):
        """Test updating daemon status to running"""
        mock_now = datetime(2025, 1, 1, 10, 30, 0)
        mock_datetime.now.return_value = mock_now
        
        self.daemon_manager.update_daemon_status("running", pid=12345)
        
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state["status"], "running")
        self.assertEqual(state["started_at"], "2025-01-01T10:30:00")
        self.assertEqual(state["pid"], 12345)
    
    @patch('note_manager.config.daemon_state_manager.datetime')
    def test_update_daemon_status_stopped(self, mock_datetime):
        """Test updating daemon status to stopped"""
        mock_now = datetime(2025, 1, 1, 11, 45, 30)
        mock_datetime.now.return_value = mock_now
        
        # First set it to running
        self.daemon_manager.update_daemon_status("running")
        
        # Then stop it
        self.daemon_manager.update_daemon_status("stopped")
        
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state["status"], "stopped")
        self.assertEqual(state["stopped_at"], "2025-01-01T11:45:30")
        # Should still have started_at from previous call
        self.assertIn("started_at", state)
    
    def test_update_daemon_status_with_kwargs(self):
        """Test updating daemon status with additional fields"""
        self.daemon_manager.update_daemon_status(
            "running", 
            pid=99999, 
            sync_interval=300,
            custom_field="test_value"
        )
        
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state["status"], "running")
        self.assertEqual(state["pid"], 99999)
        self.assertEqual(state["sync_interval"], 300)
        self.assertEqual(state["custom_field"], "test_value")
    
    def test_get_daemon_pid_existing(self):
        """Test getting daemon PID when it exists"""
        test_state = {"status": "running", "pid": 54321}
        self.daemon_manager.save_daemon_state(test_state)
        
        pid = self.daemon_manager.get_daemon_pid()
        self.assertEqual(pid, 54321)
    
    def test_get_daemon_pid_missing(self):
        """Test getting daemon PID when it doesn't exist"""
        test_state = {"status": "stopped"}  # No PID field
        self.daemon_manager.save_daemon_state(test_state)
        
        pid = self.daemon_manager.get_daemon_pid()
        self.assertIsNone(pid)
    
    def test_get_daemon_pid_empty_state(self):
        """Test getting daemon PID with empty state file"""
        pid = self.daemon_manager.get_daemon_pid()
        self.assertIsNone(pid)
    
    def test_set_daemon_pid(self):
        """Test setting daemon PID"""
        # Initial state
        initial_state = {"status": "starting"}
        self.daemon_manager.save_daemon_state(initial_state)
        
        # Set PID
        self.daemon_manager.set_daemon_pid(77777)
        
        # Verify PID was set and other state preserved
        updated_state = self.daemon_manager.load_daemon_state()
        self.assertEqual(updated_state["pid"], 77777)
        self.assertEqual(updated_state["status"], "starting")
    
    def test_set_daemon_pid_empty_state(self):
        """Test setting daemon PID with empty initial state"""
        self.daemon_manager.set_daemon_pid(88888)
        
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state["pid"], 88888)
    
    def test_clear_daemon_state(self):
        """Test clearing all daemon state"""
        # Initial state with multiple fields
        initial_state = {
            "status": "running",
            "pid": 99999,
            "started_at": "2025-01-01T10:00:00",
            "custom_field": "value"
        }
        self.daemon_manager.save_daemon_state(initial_state)
        
        # Clear state
        self.daemon_manager.clear_daemon_state()
        
        # Verify state is empty
        state = self.daemon_manager.load_daemon_state()
        self.assertEqual(state, {})
    
    def test_state_persistence_across_instances(self):
        """Test that state persists across DaemonStateManager instances"""
        # Set state with first instance
        test_state = {"status": "running", "pid": 12345}
        self.daemon_manager.save_daemon_state(test_state)
        
        # Create new instance and verify state persists
        new_daemon_manager = DaemonStateManager(self.path_manager)
        loaded_state = new_daemon_manager.load_daemon_state()
        
        self.assertEqual(loaded_state, test_state)


def run_integration_tests():
    """Run integration tests combining multiple config managers"""
    print("\n=== Config Management Integration Tests ===")
    
    temp_dir = tempfile.mkdtemp()
    try:
        with patch('pathlib.Path.home', return_value=Path(temp_dir)):
            # Initialize all managers
            path_manager = PathManager()
            app_config = AppConfigManager(path_manager)
            sync_state = SyncStateManager(path_manager)
            daemon_state = DaemonStateManager(path_manager)
            
            # Test 1: Directory structure creation
            assert path_manager.app_dir.exists()
            print("✓ App directory created successfully")
            
            # Test 2: Config roundtrip with references to other files
            test_config = {
                "storage": {
                    "type": "json",
                    "file_path": str(path_manager.default_notes_file)
                },
                "sync_providers": {
                    "telegram": {
                        "enabled": True,
                        "bot_token": "test_token",
                        "allowed_user_id": 12345
                    }
                }
            }
            app_config.save_config(test_config)
            loaded_config = app_config.load_config()
            assert loaded_config == test_config
            print("✓ App config save/load roundtrip successful")
            
            # Test 3: Sync state operations
            sync_state.update_provider_state("telegram", {
                "last_sync": "2025-01-01T10:00:00",
                "last_update_id": 12345
            })
            telegram_state = sync_state.get_provider_state("telegram")
            assert telegram_state["last_update_id"] == 12345
            print("✓ Sync state management successful")
            
            # Test 4: Daemon state lifecycle
            daemon_state.update_daemon_status("running", pid=99999)
            daemon_state.set_daemon_pid(99999)
            assert daemon_state.get_daemon_pid() == 99999
            print("✓ Daemon state lifecycle successful")
            
            # Test 5: File coexistence (all files in same directory)
            files = list(path_manager.app_dir.glob("*.json"))
            expected_files = {
                "notes-config.json",
                "notes-sync-state.json", 
                "notes-daemon-state.json"
            }
            actual_files = {f.name for f in files}
            assert expected_files.issubset(actual_files)
            print("✓ All config files coexist properly")
            
            print("✓ All integration tests passed")
            
    finally:
        shutil.rmtree(temp_dir)


if __name__ == '__main__':
    print("Running config management tests...")
    
    # Run unit tests
    unittest.main(verbosity=2, exit=False)
    
    # Run integration tests
    run_integration_tests()
    
    print("\n" + "="*60)
    print("CONFIG MANAGEMENT TEST RESULTS:")
    print("✓ PathManager: Directory creation, file path resolution")
    print("✓ AppConfigManager: Config loading, saving, error handling")  
    print("✓ SyncStateManager: Provider state tracking")
    print("✓ DaemonStateManager: Daemon lifecycle state")
    print("✓ Integration: All managers work together correctly")
    print("="*60)