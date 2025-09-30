#!/usr/bin/env python3

import unittest
import tempfile
import os
from datetime import datetime, date, time, timedelta
from pathlib import Path

from note_manager.models.time_entry import TimeEntry, TimeWindow
from note_manager.storage.sqlite_time_storage import SqliteTimeStorage
from note_manager.services.time_tracking_service import TimeTrackingService
from note_manager.plugins.time_plugin import TimeTrackingPlugin
from note_manager.plugins.command_system import Command, PluginManager
from note_manager.cli.time_tracking_cli import TimeTrackingCLI
from note_manager.config.path_manager import PathManager
from note_manager.models.note import Note


class MockPathManager:
    """Mock PathManager for testing"""
    def __init__(self, temp_dir):
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(exist_ok=True)
    
    def get_app_dir(self):
        return self.temp_dir


class TestTimeEntry(unittest.TestCase):
    """Test TimeEntry model"""
    
    def test_time_entry_creation(self):
        """Test basic TimeEntry creation"""
        start_time = datetime(2025, 9, 29, 9, 0)
        end_time = datetime(2025, 9, 29, 10, 30)
        
        entry = TimeEntry(
            activity="meeting",
            start_time=start_time,
            end_time=end_time,
            duration_minutes=90,
            note_id=123,
            date="2025-09-29"
        )
        
        self.assertEqual(entry.activity, "meeting")
        self.assertEqual(entry.duration_minutes, 90)
        self.assertEqual(entry.note_id, 123)
    
    def test_time_entry_serialization(self):
        """Test TimeEntry to_dict and from_dict"""
        start_time = datetime(2025, 9, 29, 9, 0)
        end_time = datetime(2025, 9, 29, 10, 30)
        
        entry = TimeEntry(
            activity="coding",
            start_time=start_time,
            end_time=end_time,
            duration_minutes=90,
            note_id=456,
            date="2025-09-29"
        )
        
        # Serialize and deserialize
        data = entry.to_dict()
        restored_entry = TimeEntry.from_dict(data)
        
        self.assertEqual(entry.activity, restored_entry.activity)
        self.assertEqual(entry.start_time, restored_entry.start_time)
        self.assertEqual(entry.end_time, restored_entry.end_time)
        self.assertEqual(entry.duration_minutes, restored_entry.duration_minutes)


class TestTimeWindow(unittest.TestCase):
    """Test TimeWindow logic"""
    
    def setUp(self):
        # Standard 8:00-00:00 window
        self.window = TimeWindow(
            start_time=time(8, 0),
            end_time=time(0, 0)  # midnight
        )
    
    def test_within_window_normal_hours(self):
        """Test times within normal working hours"""
        dt = datetime(2025, 9, 29, 10, 30)
        self.assertTrue(self.window.is_within_window(dt))
        
        dt = datetime(2025, 9, 29, 15, 45)
        self.assertTrue(self.window.is_within_window(dt))
    
    def test_within_window_evening(self):
        """Test times in evening before midnight"""
        dt = datetime(2025, 9, 29, 23, 30)
        self.assertTrue(self.window.is_within_window(dt))
    
    def test_within_window_midnight(self):
        """Test midnight boundary"""
        dt = datetime(2025, 9, 29, 0, 0)
        self.assertTrue(self.window.is_within_window(dt))
    
    def test_outside_window_early_morning(self):
        """Test times before window start"""
        dt = datetime(2025, 9, 29, 7, 30)
        self.assertFalse(self.window.is_within_window(dt))
        
        dt = datetime(2025, 9, 29, 2, 15)
        self.assertFalse(self.window.is_within_window(dt))
    
    def test_window_start_for_date(self):
        """Test getting window start for a date"""
        dt = datetime(2025, 9, 29, 15, 30)
        start = self.window.get_window_start_for_date(dt)
        
        expected = datetime(2025, 9, 29, 8, 0)
        self.assertEqual(start, expected)


class TestSqliteTimeStorage(unittest.TestCase):
    """Test SQLite time storage implementation"""
    
    def setUp(self):
        """Set up test database"""
        self.temp_dir = tempfile.mkdtemp()
        self.path_manager = MockPathManager(self.temp_dir)
        self.storage = SqliteTimeStorage(self.path_manager)
    
    def tearDown(self):
        """Clean up test database"""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_add_and_retrieve_entries(self):
        """Test adding and retrieving entries"""
        entries = [
            TimeEntry(
                activity="meeting",
                start_time=datetime(2025, 9, 29, 9, 0),
                end_time=datetime(2025, 9, 29, 10, 0),
                duration_minutes=60,
                note_id=1,
                date="2025-09-29"
            ),
            TimeEntry(
                activity="coding",
                start_time=datetime(2025, 9, 29, 10, 0),
                end_time=datetime(2025, 9, 29, 11, 30),
                duration_minutes=90,
                note_id=2,
                date="2025-09-29"
            )
        ]
        
        # Add entries
        self.storage.add_entries(entries)
        
        # Retrieve by date
        retrieved = self.storage.get_entries_for_date(date(2025, 9, 29))
        self.assertEqual(len(retrieved), 2)
        self.assertEqual(retrieved[0].activity, "meeting")
        self.assertEqual(retrieved[1].activity, "coding")
    
    def test_get_last_entry(self):
        """Test getting the most recent entry"""
        entries = [
            TimeEntry(
                activity="early",
                start_time=datetime(2025, 9, 28, 9, 0),
                end_time=datetime(2025, 9, 28, 10, 0),
                duration_minutes=60,
                note_id=1,
                date="2025-09-28"
            ),
            TimeEntry(
                activity="later",
                start_time=datetime(2025, 9, 29, 15, 0),
                end_time=datetime(2025, 9, 29, 16, 0),
                duration_minutes=60,
                note_id=2,
                date="2025-09-29"
            )
        ]
        
        self.storage.add_entries(entries)
        
        last_entry = self.storage.get_last_entry()
        self.assertIsNotNone(last_entry)
        self.assertEqual(last_entry.activity, "later")
    
    def test_activity_totals(self):
        """Test activity totals calculation"""
        entries = [
            TimeEntry("meeting", datetime(2025, 9, 29, 9, 0), datetime(2025, 9, 29, 10, 0), 60, 1, "2025-09-29"),
            TimeEntry("meeting", datetime(2025, 9, 29, 14, 0), datetime(2025, 9, 29, 15, 0), 60, 2, "2025-09-29"),
            TimeEntry("coding", datetime(2025, 9, 29, 10, 0), datetime(2025, 9, 29, 12, 0), 120, 3, "2025-09-29")
        ]
        
        self.storage.add_entries(entries)
        
        totals = self.storage.get_activity_totals_for_date(date(2025, 9, 29))
        self.assertEqual(totals["meeting"], 120)  # 60 + 60
        self.assertEqual(totals["coding"], 120)


class TestTimeTrackingService(unittest.TestCase):
    """Test TimeTrackingService business logic"""
    
    def setUp(self):
        """Set up service with mock storage"""
        self.temp_dir = tempfile.mkdtemp()
        self.path_manager = MockPathManager(self.temp_dir)
        self.storage = SqliteTimeStorage(self.path_manager)
        self.window = TimeWindow(time(8, 0), time(0, 0))
        self.service = TimeTrackingService(self.storage, self.window)
    
    def tearDown(self):
        """Clean up"""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_track_single_activity_no_previous(self):
        """Test tracking single activity with no previous entries"""
        end_time = datetime(2025, 9, 29, 10, 0)
        
        entries = self.service.track_activities(["meeting"], end_time, 1)
        
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].activity, "meeting")
        self.assertEqual(entries[0].duration_minutes, 120)  # 8:00-10:00 = 2 hours
        self.assertEqual(entries[0].start_time, datetime(2025, 9, 29, 8, 0))
        self.assertEqual(entries[0].end_time, end_time)
    
    def test_track_multiple_activities(self):
        """Test tracking multiple activities with time splitting"""
        # Add a previous entry
        prev_entry = TimeEntry(
            "setup", 
            datetime(2025, 9, 29, 8, 0), 
            datetime(2025, 9, 29, 9, 0), 
            60, 1, "2025-09-29"
        )
        self.storage.add_entries([prev_entry])
        
        # Track multiple activities
        end_time = datetime(2025, 9, 29, 11, 0)
        entries = self.service.track_activities(["meeting", "coding"], end_time, 2)
        
        self.assertEqual(len(entries), 2)
        
        # Should split 2 hours (9:00-11:00) evenly
        self.assertEqual(entries[0].duration_minutes, 60)  # meeting: 60 min
        self.assertEqual(entries[1].duration_minutes, 60)  # coding: 60 min
        
        self.assertEqual(entries[0].activity, "meeting")
        self.assertEqual(entries[1].activity, "coding")
    
    def test_track_outside_window(self):
        """Test tracking outside time window"""
        # Try to track at 3 AM (outside 8:00-00:00 window)
        end_time = datetime(2025, 9, 29, 3, 0)
        
        entries = self.service.track_activities(["late night work"], end_time, 1)
        
        # Should return empty list (outside window)
        self.assertEqual(len(entries), 0)
    
    def test_track_across_midnight_boundary(self):
        """Test tracking that crosses midnight boundary"""
        # Add entry at 23:50
        prev_entry = TimeEntry(
            "evening work", 
            datetime(2025, 9, 29, 22, 0), 
            datetime(2025, 9, 29, 23, 50), 
            110, 1, "2025-09-29"
        )
        self.storage.add_entries([prev_entry])
        
        # Track activity ending at 00:30 (should clip to 00:00)
        end_time = datetime(2025, 9, 30, 0, 30)
        entries = self.service.track_activities(["late work"], end_time, 2)
        
        self.assertEqual(len(entries), 1)
        # Should only track from 23:50 to 00:00 = 10 minutes
        self.assertEqual(entries[0].duration_minutes, 10)
        self.assertEqual(entries[0].end_time, datetime(2025, 9, 30, 0, 0))


class TestTimeTrackingPlugin(unittest.TestCase):
    """Test TimeTrackingPlugin command processing"""
    
    def setUp(self):
        """Set up plugin with mock service"""
        self.temp_dir = tempfile.mkdtemp()
        self.path_manager = MockPathManager(self.temp_dir)
        self.storage = SqliteTimeStorage(self.path_manager)
        self.window = TimeWindow(time(8, 0), time(0, 0))
        self.service = TimeTrackingService(self.storage, self.window)
        self.plugin = TimeTrackingPlugin(self.service)
    
    def tearDown(self):
        """Clean up"""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_can_handle_track_command(self):
        """Test plugin can handle track commands"""
        command = Command("track", "meeting", 0)
        self.assertTrue(self.plugin.can_handle(command))
        
        command = Command("todo", "buy milk", 0)
        self.assertFalse(self.plugin.can_handle(command))
    
    def test_execute_single_activity(self):
        """Test executing single activity command"""
        command = Command("track", "meeting", 0)
        note = Note(1, "2025-09-29T10:00:00", "Some note content")
        
        result = self.plugin.execute(command, note)
        
        self.assertTrue(result.success)
        self.assertIn("meeting", result.message)
        self.assertEqual(result.data["activities"], ["meeting"])
        self.assertEqual(result.data["entries_created"], 1)
    
    def test_execute_multiple_activities(self):
        """Test executing multiple activities command"""
        command = Command("track", "meeting, coding, review", 0)
        note = Note(1, "2025-09-29T12:00:00", "Some note content")
        
        result = self.plugin.execute(command, note)
        
        self.assertTrue(result.success)
        self.assertEqual(result.data["activities"], ["meeting", "coding", "review"])
        self.assertEqual(result.data["entries_created"], 3)
    
    def test_execute_empty_activities(self):
        """Test executing command with empty activities"""
        command = Command("track", "", 0)
        note = Note(1, "2025-09-29T10:00:00", "Some note content")
        
        result = self.plugin.execute(command, note)
        
        self.assertFalse(result.success)
        self.assertIn("No activities specified", result.message)


class TestTimeTrackingCLI(unittest.TestCase):
    """Test TimeTrackingCLI command parsing"""
    
    def setUp(self):
        """Set up CLI with mock service"""
        self.temp_dir = tempfile.mkdtemp()
        self.path_manager = MockPathManager(self.temp_dir)
        self.storage = SqliteTimeStorage(self.path_manager)
        self.window = TimeWindow(time(8, 0), time(0, 0))
        self.service = TimeTrackingService(self.storage, self.window)
        self.cli = TimeTrackingCLI(self.service)
    
    def tearDown(self):
        """Clean up"""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_track_command_parsing(self):
        """Test parsing track commands"""
        # Test basic command parsing without time dependency
        
        # Test valid tracking command format
        result = self.cli.handle_track_command(['"meeting"'])
        # Should contain either "Tracked" or "No time entries" (both are valid responses)
        self.assertTrue("Tracked" in result or "No time entries" in result)
        
        # Test multiple activities parsing
        result = self.cli.handle_track_command(['"meeting, coding"'])
        self.assertTrue("Tracked" in result or "No time entries" in result)
        
        # Test empty activities
        result = self.cli.handle_track_command(['""'])
        self.assertIn("No activities", result)
    
    def test_report_command_parsing(self):
        """Test parsing report commands"""
        # Add some test data
        entries = [
            TimeEntry("meeting", datetime(2025, 9, 29, 9, 0), datetime(2025, 9, 29, 10, 0), 60, 1, "2025-09-29"),
            TimeEntry("coding", datetime(2025, 9, 29, 10, 0), datetime(2025, 9, 29, 12, 0), 120, 2, "2025-09-29")
        ]
        self.storage.add_entries(entries)
        
        # Test today report (will be empty since we're not on 2025-09-29)
        result = self.cli.handle_track_command(["today"])
        self.assertIn("No activities", result)  # No data for actual today
    
    def test_export_command_parsing(self):
        """Test parsing export commands"""
        # Add some test data first
        entries = [
            TimeEntry("meeting", datetime(2025, 9, 29, 9, 0), datetime(2025, 9, 29, 10, 0), 60, 1, "2025-09-29"),
            TimeEntry("coding", datetime(2025, 9, 29, 10, 0), datetime(2025, 9, 29, 12, 0), 120, 2, "2025-09-29")
        ]
        self.storage.add_entries(entries)
        
        # Test CSV export
        result = self.cli.handle_track_command(["export", "csv"])
        self.assertIn("CSV export", result)
        
        # Test invalid export format
        result = self.cli.handle_track_command(["export", "xml"])
        self.assertIn("Only CSV export", result)


if __name__ == "__main__":
    unittest.main()