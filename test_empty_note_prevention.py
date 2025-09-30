#!/usr/bin/env python3

import unittest
import tempfile
import shutil
from datetime import datetime

from note_manager.models.note import Note
from note_manager.core.note_manager import NoteManager
from note_manager.storage.json_storage import JsonStorageBackend
from note_manager.config.path_manager import PathManager


class MockPathManager:
    """Mock PathManager for testing"""
    def __init__(self, temp_dir):
        from pathlib import Path
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(exist_ok=True)
    
    def get_app_dir(self):
        return self.temp_dir


class TestEmptyNotePrevention(unittest.TestCase):
    """Test that empty notes (containing only commands) are not stored"""
    
    def setUp(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.path_manager = MockPathManager(self.temp_dir)
        self.storage = JsonStorageBackend(str(self.path_manager.get_app_dir() / "notes.json"))
        self.note_manager = NoteManager(self.storage)
    
    def tearDown(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    def test_should_create_note_with_content(self):
        """Test that notes with actual content should be created"""
        content = "This is a real note with content"
        self.assertTrue(Note.should_create_note(content))
        
        content_with_commands = "Meeting notes\n$track meeting\nDiscussed project timeline"
        self.assertTrue(Note.should_create_note(content_with_commands))
    
    def test_should_not_create_note_only_commands(self):
        """Test that notes with only commands should not be created"""
        content = "$track meeting"
        self.assertFalse(Note.should_create_note(content))
        
        content_multiple = "$track meeting, review\n$track coding"
        self.assertFalse(Note.should_create_note(content_multiple))
    
    def test_should_not_create_note_only_empty_lines(self):
        """Test that notes with only empty lines should not be created"""
        content = "\n\n\n"
        self.assertFalse(Note.should_create_note(content))
        
        content_with_commands = "\n$track meeting\n\n$track coding\n"
        self.assertFalse(Note.should_create_note(content_with_commands))
    
    def test_should_not_create_note_whitespace_only(self):
        """Test that notes with only whitespace should not be created"""
        content = "   \t   \n  \t  "
        self.assertFalse(Note.should_create_note(content))
        
        content_with_commands = "  \n$track meeting\n  \t  "
        self.assertFalse(Note.should_create_note(content_with_commands))
    
    def test_note_manager_skips_empty_notes(self):
        """Test that NoteManager.add_note skips empty notes"""
        # Add note with only commands
        result = self.note_manager.add_note("$track meeting, coding")
        self.assertIsNone(result)  # Should return None (not created)
        
        # Verify no notes were added
        notes = self.note_manager.get_recent_notes()
        self.assertEqual(len(notes), 0)
    
    def test_note_manager_creates_notes_with_content(self):
        """Test that NoteManager.add_note creates notes with actual content"""
        # Add note with content and commands
        result = self.note_manager.add_note("Meeting notes\n$track meeting\nDiscussed timeline")
        self.assertIsNotNone(result)  # Should return note ID
        
        # Verify note was added
        notes = self.note_manager.get_recent_notes()
        self.assertEqual(len(notes), 1)
        
        # Verify content doesn't include commands but has real content
        note = notes[0]
        self.assertNotIn("$track", note.content)
        # "Meeting notes" becomes the header, content is the rest
        self.assertEqual(note.header, "Meeting notes")
        self.assertIn("Discussed timeline", note.content)
    
    def test_note_manager_mixed_scenario(self):
        """Test mixed scenario with both empty and content notes"""
        # Try to add several notes
        results = []
        
        # This should be skipped (only commands)
        results.append(self.note_manager.add_note("$track meeting"))
        
        # This should be created (has content)
        results.append(self.note_manager.add_note("Standup meeting\n$track standup"))
        
        # This should be skipped (only empty lines and commands)
        results.append(self.note_manager.add_note("\n\n$track coding\n\n"))
        
        # This should be created (has content)
        results.append(self.note_manager.add_note("Fixed bug in authentication"))
        
        # Check results
        self.assertIsNone(results[0])      # Skipped
        self.assertIsNotNone(results[1])   # Created
        self.assertIsNone(results[2])      # Skipped  
        self.assertIsNotNone(results[3])   # Created
        
        # Verify only 2 notes were actually stored
        notes = self.note_manager.get_recent_notes()
        self.assertEqual(len(notes), 2)
        
        # Verify content - check headers and content separately  
        headers = [note.header for note in notes]
        contents = [note.content for note in notes]
        
        # Check actual content based on debug findings
        # "Standup meeting" becomes header with remaining content
        # "Fixed bug..." is single-line (no header, all content)
        all_text = headers + contents  # Check both headers and contents
        self.assertTrue(any("Standup meeting" in text for text in all_text))
        self.assertTrue(any("Fixed bug" in text for text in all_text))
    
    def test_note_is_empty_after_processing(self):
        """Test Note.is_empty_after_processing method"""
        # Note with only commands should be empty after processing
        note1 = Note(1, "2025-09-29T10:00:00", "$track meeting")
        self.assertTrue(note1.is_empty_after_processing())
        
        # Note with content should not be empty
        note2 = Note(2, "2025-09-29T10:00:00", "Meeting notes\n$track meeting")
        self.assertFalse(note2.is_empty_after_processing())
        
        # Note with only whitespace after command removal should be empty
        note3 = Note(3, "2025-09-29T10:00:00", "\n\n$track meeting\n\n")
        self.assertTrue(note3.is_empty_after_processing())
    
    def test_header_only_notes(self):
        """Test notes that become single-line after command processing"""
        # Multi-line note where middle lines are commands  
        content = "Daily standup\n$track standup\n$track planning"
        
        # Should create note because content remains after command removal
        result = self.note_manager.add_note(content)
        self.assertIsNotNone(result)
        
        # Verify note structure
        notes = self.note_manager.get_recent_notes()
        self.assertEqual(len(notes), 1)
        
        note = notes[0]
        # Single-line after processing, so no header
        self.assertEqual(note.header, "")
        self.assertEqual(note.content, "Daily standup")  # Content preserved
        self.assertFalse(note.is_empty_after_processing())  # Not empty because has content
        
        # Test true header case - where content remains multi-line after processing  
        content2 = "Sprint review\n$track meeting\nDiscussed user feedback\nPlanning next sprint"
        result2 = self.note_manager.add_note(content2)
        self.assertIsNotNone(result2)
        
        notes = self.note_manager.get_recent_notes()
        self.assertEqual(len(notes), 2)
        
        note2 = notes[0]  # Most recent first
        self.assertEqual(note2.header, "Sprint review") 
        self.assertIn("Discussed user feedback", note2.content)
        self.assertIn("Planning next sprint", note2.content)


if __name__ == "__main__":
    unittest.main()