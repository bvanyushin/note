#!/usr/bin/env python3
"""
Comprehensive test suite for core note manager functionality.
This covers the critical business logic that wasn't previously tested.
"""

import unittest
import tempfile
import json
import os
from datetime import datetime, date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import sys
sys.path.insert(0, '.')

from note_manager.models.note import Note
from note_manager.core.note_manager import NoteManager
from note_manager.storage.json_storage import JsonStorageBackend
from note_manager.core.line_processor import LineProcessor, LineModification, ReviewAction
from note_manager.core.review_engine import ReviewEngine, ReviewSession
from note_manager.core.sync_manager import SyncManager


class TestNoteManagerCore(unittest.TestCase):
    """Test core NoteManager functionality"""
    
    def setUp(self):
        # Create temporary file for testing
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        self.temp_file.close()
        
        self.storage = JsonStorageBackend(self.temp_file.name)
        self.manager = NoteManager(self.storage)
    
    def tearDown(self):
        # Clean up temp file
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    def test_add_note_basic(self):
        """Test basic note addition"""
        note_id = self.manager.add_note("Test content")
        self.assertEqual(note_id, 1, "First note should have ID 1")
        
        # Verify note was added
        note = self.manager.get_note(note_id)
        self.assertIsNotNone(note, "Added note should be retrievable")
        self.assertEqual(note.content, "Test content")
    
    def test_add_note_with_timestamp(self):
        """Test adding note with custom timestamp"""
        custom_timestamp = "2025-01-01T12:00:00"
        note_id = self.manager.add_note("Test", timestamp=custom_timestamp)
        
        note = self.manager.get_note(note_id)
        self.assertEqual(note.timestamp, custom_timestamp)
    
    def test_unique_id_generation(self):
        """Test that notes get unique sequential IDs"""
        id1 = self.manager.add_note("Note 1")
        id2 = self.manager.add_note("Note 2")
        id3 = self.manager.add_note("Note 3")
        
        self.assertEqual([id1, id2, id3], [1, 2, 3], "IDs should be sequential")
    
    def test_search_notes_case_insensitive(self):
        """Test search functionality is case-insensitive"""
        self.manager.add_note("Python Programming")
        self.manager.add_note("Java Development") 
        self.manager.add_note("python scripts")
        
        results = self.manager.search_notes("PYTHON")
        self.assertEqual(len(results), 2, "Should find both Python notes")
        
        contents = [note.content for note in results]
        self.assertIn("Python Programming", contents)
        self.assertIn("python scripts", contents)
    
    def test_search_notes_partial_match(self):
        """Test search with partial content matches"""
        self.manager.add_note("Meeting with client about project")
        self.manager.add_note("Project deadline tomorrow")
        self.manager.add_note("Random note")
        
        results = self.manager.search_notes("project")
        self.assertEqual(len(results), 2, "Should find both notes containing 'project'")
    
    def test_get_notes_for_date(self):
        """Test date filtering functionality"""
        # Add notes with specific timestamps
        self.manager.add_note("Today note", timestamp="2025-01-15T10:00:00")
        self.manager.add_note("Today note 2", timestamp="2025-01-15T15:30:00")
        self.manager.add_note("Yesterday note", timestamp="2025-01-14T12:00:00")
        
        target_date = date(2025, 1, 15)
        results = self.manager.get_notes_for_date(target_date)
        
        self.assertEqual(len(results), 2, "Should find exactly 2 notes for 2025-01-15")
        for note in results:
            self.assertEqual(note.get_datetime().date(), target_date)
    
    def test_get_notes_for_date_range(self):
        """Test date range filtering"""
        # Add notes across multiple days
        self.manager.add_note("Jan 10", timestamp="2025-01-10T10:00:00")
        self.manager.add_note("Jan 12", timestamp="2025-01-12T10:00:00") 
        self.manager.add_note("Jan 15", timestamp="2025-01-15T10:00:00")
        self.manager.add_note("Jan 20", timestamp="2025-01-20T10:00:00")
        
        start_date = date(2025, 1, 11)
        end_date = date(2025, 1, 16)
        results = self.manager.get_notes_for_date_range(start_date, end_date)
        
        self.assertEqual(len(results), 2, "Should find notes for Jan 12 and Jan 15")
        dates = [note.get_datetime().date() for note in results]
        self.assertIn(date(2025, 1, 12), dates)
        self.assertIn(date(2025, 1, 15), dates)
    
    def test_update_note_success(self):
        """Test successful note update"""
        note_id = self.manager.add_note("Original content")
        original_note = self.manager.get_note(note_id)
        
        # Update the note
        updated_note = Note(
            id=note_id,
            timestamp=original_note.timestamp,
            content="Updated content",
            note_type=original_note.type
        )
        
        result = self.manager.update_note(updated_note)
        self.assertTrue(result, "Update should succeed")
        
        # Verify update
        retrieved = self.manager.get_note(note_id)
        self.assertEqual(retrieved.content, "Updated content")
    
    def test_update_nonexistent_note(self):
        """Test updating non-existent note returns False"""
        fake_note = Note(id=999, timestamp="2025-01-01T10:00:00", content="Fake")
        result = self.manager.update_note(fake_note)
        self.assertFalse(result, "Updating non-existent note should return False")
    
    def test_delete_note_success(self):
        """Test successful note deletion"""
        note_id = self.manager.add_note("To be deleted")
        
        result = self.manager.delete_note(note_id)
        self.assertTrue(result, "Deletion should succeed")
        
        # Verify deletion
        retrieved = self.manager.get_note(note_id)
        self.assertIsNone(retrieved, "Deleted note should not be retrievable")
    
    def test_delete_nonexistent_note(self):
        """Test deleting non-existent note returns False"""
        result = self.manager.delete_note(999)
        self.assertFalse(result, "Deleting non-existent note should return False")
    
    def test_get_recent_notes_ordering(self):
        """Test that recent notes are returned in reverse chronological order"""
        # Add notes with different timestamps
        self.manager.add_note("Oldest", timestamp="2025-01-01T10:00:00")
        self.manager.add_note("Middle", timestamp="2025-01-02T10:00:00") 
        self.manager.add_note("Newest", timestamp="2025-01-03T10:00:00")
        
        recent = self.manager.get_recent_notes(limit=3)
        
        # Should be ordered newest to oldest
        self.assertEqual(recent[0].content, "Newest")
        self.assertEqual(recent[1].content, "Middle")  
        self.assertEqual(recent[2].content, "Oldest")
    
    def test_get_recent_notes_limit(self):
        """Test that recent notes respects limit parameter"""
        # Add more notes than the limit
        for i in range(5):
            self.manager.add_note(f"Note {i}")
        
        recent = self.manager.get_recent_notes(limit=3)
        self.assertEqual(len(recent), 3, "Should respect limit parameter")


class TestJsonStorageBackend(unittest.TestCase):
    """Test JSON storage functionality"""
    
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        self.temp_file.close()
        self.storage = JsonStorageBackend(self.temp_file.name)
    
    def tearDown(self):
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    def test_load_from_nonexistent_file(self):
        """Test loading from non-existent file returns empty list"""
        # Use non-existent file path
        storage = JsonStorageBackend("/nonexistent/path/notes.json")
        notes = storage.load_notes()
        self.assertEqual(notes, [], "Should return empty list for non-existent file")
    
    def test_load_from_corrupted_json(self):
        """Test loading from corrupted JSON file"""
        # Write invalid JSON
        with open(self.temp_file.name, 'w') as f:
            f.write("{ invalid json content")
        
        with patch('builtins.print') as mock_print:
            notes = self.storage.load_notes()
            self.assertEqual(notes, [], "Should return empty list for corrupted JSON")
            mock_print.assert_called()  # Should print warning
    
    def test_save_and_load_roundtrip(self):
        """Test that saving and loading preserves data exactly"""
        original_notes = [
            Note(1, "2025-01-01T10:00:00", "First note"),
            Note(2, "2025-01-01T11:00:00", "Second note with\nmultiple lines")
        ]
        
        self.storage.save_notes(original_notes)
        loaded_notes = self.storage.load_notes()
        
        self.assertEqual(len(loaded_notes), 2)
        self.assertEqual(loaded_notes[0].content, "First note")
        self.assertEqual(loaded_notes[1].content, "Second note with\nmultiple lines")
    
    def test_transaction_commit(self):
        """Test transaction commit removes backup"""
        # Save some initial data
        notes = [Note(1, "2025-01-01T10:00:00", "Test")]
        self.storage.save_notes(notes)
        
        # Start transaction
        transaction = self.storage.begin_transaction()
        self.assertTrue(transaction.is_active)
        
        # Backup should exist
        if transaction.backup_data:
            self.assertTrue(Path(transaction.backup_data).exists())
        
        # Commit transaction
        result = self.storage.commit_transaction(transaction)
        self.assertTrue(result)
        self.assertFalse(transaction.is_active)
        
        # Backup should be removed
        if transaction.backup_data:
            self.assertFalse(Path(transaction.backup_data).exists())
    
    def test_transaction_rollback(self):
        """Test transaction rollback restores backup"""
        # Save initial data
        original_notes = [Note(1, "2025-01-01T10:00:00", "Original")]
        self.storage.save_notes(original_notes)
        
        # Start transaction and modify data
        transaction = self.storage.begin_transaction()
        modified_notes = [Note(1, "2025-01-01T10:00:00", "Modified")]
        self.storage.save_notes(modified_notes)
        
        # Rollback
        result = self.storage.rollback_transaction(transaction)
        self.assertTrue(result)
        
        # Data should be restored to original
        loaded_notes = self.storage.load_notes()
        self.assertEqual(loaded_notes[0].content, "Original")


class TestLineProcessor(unittest.TestCase):
    """Test line processing functionality"""
    
    def setUp(self):
        self.processor = LineProcessor()
        self.note = Note(1, "2025-01-01T10:00:00", "Line 1\nLine 2\nLine 3")
    
    def test_apply_single_edit_modification(self):
        """Test applying single edit modification"""
        modifications = [
            LineModification(note_id=1, line_index=1, action=ReviewAction.EDIT, new_content="Modified Line 2")
        ]
        
        result = self.processor.apply_modifications(self.note, modifications)
        expected_content = "Line 1\nModified Line 2\nLine 3"
        self.assertEqual(result.content, expected_content)
    
    def test_apply_remove_modification(self):
        """Test applying remove modification"""
        modifications = [
            LineModification(note_id=1, line_index=1, action=ReviewAction.REMOVE)
        ]
        
        result = self.processor.apply_modifications(self.note, modifications)
        expected_content = "Line 1\nLine 3"
        self.assertEqual(result.content, expected_content)
    
    def test_apply_multiple_modifications_correct_order(self):
        """Test that multiple modifications are applied in correct order"""
        modifications = [
            LineModification(note_id=1, line_index=0, action=ReviewAction.EDIT, new_content="New Line 1"),
            LineModification(note_id=1, line_index=2, action=ReviewAction.REMOVE),  # Remove Line 3
            LineModification(note_id=1, line_index=1, action=ReviewAction.EDIT, new_content="New Line 2")
        ]
        
        result = self.processor.apply_modifications(self.note, modifications)
        expected_content = "New Line 1\nNew Line 2"
        self.assertEqual(result.content, expected_content)
    
    def test_is_note_empty_after_all_lines_removed(self):
        """Test detection of note becoming empty after modifications"""
        modifications = [
            LineModification(note_id=1, line_index=0, action=ReviewAction.REMOVE),
            LineModification(note_id=1, line_index=1, action=ReviewAction.REMOVE),
            LineModification(note_id=1, line_index=2, action=ReviewAction.REMOVE)
        ]
        
        is_empty = self.processor.is_note_empty_after_modifications(self.note, modifications)
        self.assertTrue(is_empty, "Note should be empty after all lines removed")
    
    def test_validation_catches_invalid_modifications(self):
        """Test that validation catches invalid modifications"""
        invalid_modifications = [
            LineModification(note_id=1, line_index=-1, action=ReviewAction.EDIT, new_content="Invalid"),
            LineModification(note_id=1, line_index=0, action=ReviewAction.EDIT, new_content="")  # Empty content
        ]
        
        errors = self.processor.validate_line_modifications(invalid_modifications)
        self.assertEqual(len(errors), 2, "Should catch both validation errors")
        self.assertTrue(any("Invalid line index" in error for error in errors))
        self.assertTrue(any("empty content" in error for error in errors))


class TestReviewEngineSession(unittest.TestCase):
    """Test review engine session management"""
    
    def setUp(self):
        self.mock_note_manager = Mock()
        self.mock_todo_provider = Mock()
        self.mock_line_processor = Mock()
        self.engine = ReviewEngine(self.mock_note_manager, self.mock_todo_provider, self.mock_line_processor)
        
        # Create test notes
        self.notes = [
            Note(1, "2025-01-01T10:00:00", "Note 1 Line 1\nNote 1 Line 2"),
            Note(2, "2025-01-01T11:00:00", "Note 2 Line 1"),
            Note(3, "2025-01-01T12:00:00", "Note 3 Line 1\nNote 3 Line 2\nNote 3 Line 3")
        ]
    
    def test_session_navigation_advance_within_note(self):
        """Test advancing within the same note"""
        session = ReviewSession(notes=self.notes)
        
        # Should start at note 0, line 0
        self.assertEqual(session.current_note_index, 0)
        self.assertEqual(session.current_line_index, 0)
        
        # Advance to next line within same note
        has_next = session.advance_to_next_line()
        self.assertTrue(has_next)
        self.assertEqual(session.current_note_index, 0)
        self.assertEqual(session.current_line_index, 1)
    
    def test_session_navigation_advance_to_next_note(self):
        """Test advancing to next note when reaching end of current note"""
        session = ReviewSession(notes=self.notes)
        
        # Start at note 0, advance to line 1 (last line of note 0)
        session.advance_to_next_line()
        self.assertEqual(session.current_line_index, 1)
        
        # Advance should move to note 1, line 0
        has_next = session.advance_to_next_line()
        self.assertTrue(has_next)
        self.assertEqual(session.current_note_index, 1)
        self.assertEqual(session.current_line_index, 0)
    
    def test_session_navigation_end_of_all_notes(self):
        """Test detection of end of all notes"""
        session = ReviewSession(notes=[Note(1, "2025-01-01T10:00:00", "Single line")])
        
        # Should return False when trying to advance past last line of last note
        has_next = session.advance_to_next_line()
        self.assertFalse(has_next, "Should return False at end of all notes")
    
    def test_session_go_back_within_note(self):
        """Test going back within the same note"""
        session = ReviewSession(notes=self.notes)
        
        # Advance to line 1, then go back
        session.advance_to_next_line()
        can_go_back = session.go_back_to_previous_line()
        
        self.assertTrue(can_go_back)
        self.assertEqual(session.current_line_index, 0)
    
    def test_session_go_back_to_previous_note(self):
        """Test going back to previous note"""
        session = ReviewSession(notes=self.notes)
        
        # Move to note 1, line 0
        session.advance_to_next_line()  # note 0, line 1
        session.advance_to_next_line()  # note 1, line 0
        
        # Go back should move to last line of previous note
        can_go_back = session.go_back_to_previous_line()
        self.assertTrue(can_go_back)
        self.assertEqual(session.current_note_index, 0)
        self.assertEqual(session.current_line_index, 1)  # Last line of note 0
    
    def test_processed_lines_calculation(self):
        """Test accurate processed lines calculation"""
        session = ReviewSession(notes=self.notes)
        
        # Initially at start
        self.assertEqual(session.processed_lines, 0)
        
        # After advancing once (still on note 0, but processed 0 lines completely)
        session.advance_to_next_line()
        self.assertEqual(session.processed_lines, 1)
        
        # After moving to note 1 (processed all of note 0 = 2 lines) 
        session.advance_to_next_line()
        self.assertEqual(session.processed_lines, 2)


def run_integration_tests():
    """Run integration tests that combine multiple components"""
    print("\n=== Integration Tests ===")
    
    # Test complete note lifecycle with real storage
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_file:
        try:
            storage = JsonStorageBackend(temp_file.name)
            manager = NoteManager(storage)
            
            # Add some notes
            id1 = manager.add_note("Multi-line note\nWith header content")
            id2 = manager.add_note("Single line note")
            
            # Search and retrieve
            search_results = manager.search_notes("header")
            assert len(search_results) == 1
            assert search_results[0].header == "Multi-line note"
            
            # Test note with review engine
            processor = LineProcessor()
            modifications = [
                LineModification(note_id=id1, line_index=1, action=ReviewAction.EDIT, new_content="Modified header content")
            ]
            
            original_note = manager.get_note(id1)
            modified_note = processor.apply_modifications(original_note, modifications)
            
            # Header should be preserved from original since we modified line 1, not line 0
            assert modified_note.header == "Multi-line note"
            
            print("✓ Integration test passed: Note lifecycle with headers")
            
        finally:
            os.unlink(temp_file.name)


if __name__ == '__main__':
    print("Running core logic tests...")
    
    # Run unit tests
    unittest.main(verbosity=2, exit=False)
    
    # Run integration tests
    run_integration_tests()
    
    print("\n" + "="*60)
    print("TESTING RECOMMENDATIONS:")
    print("1. Add performance tests for large datasets (1000+ notes)")
    print("2. Add concurrency tests for multi-user scenarios") 
    print("3. Add file system error simulation (permissions, disk full)")
    print("4. Add sync provider testing with mock external APIs")
    print("5. Add CLI integration tests with real user workflows")
    print("="*60)