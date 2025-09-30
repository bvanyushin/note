#!/usr/bin/env python3
"""
Integration test for the complete time tracking system
Tests the full workflow from command extraction to storage
"""

import tempfile
import shutil
from datetime import datetime, time

from note_manager.models.note import Note
from note_manager.plugins.command_system import CommandExtractor, PluginManager
from note_manager.plugins.time_plugin import TimeTrackingPlugin
from note_manager.storage.sqlite_time_storage import SqliteTimeStorage
from note_manager.services.time_tracking_service import TimeTrackingService
from note_manager.models.time_entry import TimeWindow
from note_manager.config.path_manager import PathManager


class MockPathManager:
    """Mock PathManager for testing"""
    def __init__(self, temp_dir):
        from pathlib import Path
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(exist_ok=True)
    
    def get_app_dir(self):
        return self.temp_dir


def test_full_workflow():
    """Test complete workflow: Note creation -> Command extraction -> Time tracking"""
    print("=== Time Tracking Integration Test ===\n")
    
    # Setup
    temp_dir = tempfile.mkdtemp()
    try:
        path_manager = MockPathManager(temp_dir)
        storage = SqliteTimeStorage(path_manager)
        window = TimeWindow(time(8, 0), time(0, 0))
        service = TimeTrackingService(storage, window)
        plugin = TimeTrackingPlugin(service)
        
        # Setup plugin manager
        plugin_manager = PluginManager()
        plugin_manager.register_plugin(plugin)
        
        print("1. Testing command extraction from note content...")
        
        # Test note content with tracking commands
        content = """weekly sync
backend is ready
$track meeting, review
frontend ready saturday
$track coding"""
        
        # Extract commands
        extractor = CommandExtractor()
        clean_content, commands = extractor.extract_commands(content)
        
        print(f"   Original content: {repr(content)}")
        print(f"   Clean content: {repr(clean_content)}")
        print(f"   Extracted commands: {len(commands)}")
        for cmd in commands:
            print(f"     - {cmd.command_type}: '{cmd.content}' (line {cmd.line_number})")
        
        assert len(commands) == 2
        assert commands[0].command_type == "track"
        assert commands[0].content == "meeting, review"
        assert commands[1].command_type == "track"
        assert commands[1].content == "coding"
        
        print("   ✅ Command extraction working correctly\n")
        
        print("2. Testing time tracking with realistic scenario...")
        
        # Simulate realistic time tracking scenario
        # 09:00 - First note (should get 1h from window start)
        note1 = Note(1, "2025-09-29T09:00:00", "$track setup")
        entries1 = service.track_activities(["setup"], datetime(2025, 9, 29, 9, 0), 1)
        
        print(f"   09:00 setup: {entries1[0].duration_minutes} minutes")
        assert entries1[0].duration_minutes == 60  # 8:00-9:00
        
        # 10:30 - Second note with multiple activities
        entries2 = service.track_activities(["meeting", "review"], datetime(2025, 9, 29, 10, 30), 2)
        
        print(f"   10:30 meeting: {entries2[0].duration_minutes} minutes")
        print(f"   10:30 review: {entries2[1].duration_minutes} minutes")
        assert entries2[0].duration_minutes == 45  # Split 90 minutes
        assert entries2[1].duration_minutes == 45
        
        # 12:00 - Third note
        entries3 = service.track_activities(["coding"], datetime(2025, 9, 29, 12, 0), 3)
        
        print(f"   12:00 coding: {entries3[0].duration_minutes} minutes")
        assert entries3[0].duration_minutes == 90  # 10:30-12:00
        
        print("   ✅ Time tracking calculations correct\n")
        
        print("3. Testing data persistence and querying...")
        
        # Test daily totals
        from datetime import date
        totals = storage.get_activity_totals_for_date(date(2025, 9, 29))
        
        print("   Daily totals:")
        for activity, minutes in totals.items():
            print(f"     {activity}: {minutes} minutes ({minutes/60:.1f}h)")
        
        expected_totals = {
            "setup": 60,
            "meeting": 45,
            "review": 45,
            "coding": 90
        }
        
        for activity, expected_minutes in expected_totals.items():
            assert totals[activity] == expected_minutes
        
        print("   ✅ Data persistence and querying working\n")
        
        print("4. Testing plugin integration...")
        
        # Test plugin execution
        from note_manager.plugins.command_system import Command
        command = Command("track", "documentation, testing", 0)
        note_context = Note(4, "2025-09-29T14:00:00", "Some content")
        
        result = plugin.execute(command, note_context)
        
        print(f"   Plugin result: {result.success}")
        print(f"   Message: {result.message}")
        print(f"   Activities: {result.data['activities']}")
        print(f"   Entries created: {result.data['entries_created']}")
        
        assert result.success
        assert result.data['entries_created'] == 2
        assert "documentation" in result.data['activities']
        assert "testing" in result.data['activities']
        
        print("   ✅ Plugin integration working\n")
        
        print("5. Testing edge cases...")
        
        # Test midnight boundary
        entries_late = service.track_activities(["late work"], datetime(2025, 9, 30, 0, 30), 5)
        if entries_late:
            print(f"   Late work (should clip to midnight): {entries_late[0].duration_minutes} minutes")
            # Should clip to midnight, calculating from last entry (14:00) to 00:00
            expected_late_minutes = 10 * 60  # 14:00 to 00:00 = 10 hours
            assert abs(entries_late[0].duration_minutes - expected_late_minutes) < 5  # Allow small variance
        else:
            print("   Late work correctly ignored (outside window)")
        
        print("   ✅ Edge cases handled correctly\n")
        
        print("🎉 All integration tests passed!")
        print("\nTime Tracking System Summary:")
        print("- Command extraction from note content ✅")
        print("- Time window enforcement (8:00-00:00) ✅") 
        print("- Duration calculation between timestamps ✅")
        print("- Activity splitting for multiple items ✅")
        print("- SQLite storage and querying ✅")
        print("- Plugin system integration ✅")
        print("- Edge case handling ✅")
        
    finally:
        # Cleanup
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
    test_full_workflow()