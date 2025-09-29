#!/usr/bin/env python3
"""
Test suite for new features added to note manager:
1. Note header extraction for multi-line notes
2. Fix for note_type attribute error
3. Review mode header display
4. Invalid command handling in review mode
"""

import unittest
from unittest.mock import Mock, patch
import sys
import os

# Add the note_manager package to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from note_manager.models.note import Note
from note_manager.core.line_processor import LineProcessor, LineModification, ReviewAction
from note_manager.cli.review_repl import ReviewREPL
from note_manager.cli.review_command_parser import ReviewCommandParser, InvalidCommand, SaveCommand
from note_manager.core.review_engine import ReviewEngine, ReviewSession


class TestNoteHeaderExtraction(unittest.TestCase):
    """Test note header extraction functionality"""
    
    def test_single_line_note_no_header(self):
        """Single-line notes should have empty header"""
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content='Single line note')
        self.assertEqual(note.header, '', "Single-line note should have empty header")
    
    def test_multi_line_note_has_header(self):
        """Multi-line notes should extract first line as header and exclude it from content"""
        content = 'First line header\nSecond line content\nThird line'
        note = Note(id=2, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, 'First line header', "Multi-line note should extract first line as header")
        self.assertEqual(note.content, 'Second line content\nThird line', "Content should exclude header line")
    
    def test_empty_note_no_header(self):
        """Empty notes should have empty header"""
        note = Note(id=3, timestamp='2025-01-01T10:00:00Z', content='')
        self.assertEqual(note.header, '', "Empty note should have empty header")
    
    def test_whitespace_only_single_line_no_header(self):
        """Single line with only whitespace should have empty header"""
        note = Note(id=4, timestamp='2025-01-01T10:00:00Z', content='   \t   ')
        self.assertEqual(note.header, '', "Whitespace-only single line should have empty header")
    
    def test_multi_line_with_empty_first_line(self):
        """Multi-line note with empty first line should extract header after removing empty lines"""
        content = '\nSecond line content\nThird line'
        note = Note(id=5, timestamp='2025-01-01T10:00:00Z', content=content)
        # After removing empty lines, "Second line content" becomes the header
        self.assertEqual(note.header, 'Second line content', "Should extract header after removing empty lines")
        # Content should exclude the header line
        self.assertEqual(note.content, 'Third line', "Content should exclude header line")
    
    def test_header_persistence_to_dict(self):
        """Header should be included in to_dict output"""
        content = 'Header line\nBody content'
        note = Note(id=6, timestamp='2025-01-01T10:00:00Z', content=content)
        note_dict = note.to_dict()
        self.assertIn('header', note_dict, "to_dict should include header field")
        self.assertEqual(note_dict['header'], 'Header line', "to_dict should preserve header value")
        self.assertEqual(note_dict['content'], 'Body content', "to_dict should have content without header")
    
    def test_header_persistence_from_dict(self):
        """Header should be restored from from_dict"""
        data = {
            'id': 7,
            'timestamp': '2025-01-01T10:00:00Z',
            'content': 'Body content',  # Content without header
            'type': 'note',
            'header': 'Header line'
        }
        note = Note.from_dict(data)
        self.assertEqual(note.header, 'Header line', "from_dict should restore header")
        self.assertEqual(note.content, 'Body content', "from_dict should restore content without header")
    
    def test_explicit_header_override(self):
        """Explicitly provided header should override auto-extraction"""
        content = 'Auto header\nBody content'
        note = Note(id=8, timestamp='2025-01-01T10:00:00Z', content=content, header='Custom header')
        self.assertEqual(note.header, 'Custom header', "Explicit header should override auto-extraction")
        # When header is explicit, content should just have empty lines removed
        self.assertEqual(note.content, 'Auto header\nBody content', "Content should keep all lines when header is explicit")


class TestEmptyLineRemoval(unittest.TestCase):
    """Test empty line removal functionality"""
    
    def test_remove_empty_lines_basic(self):
        """Basic empty line removal"""
        content = "Line 1\n\nLine 2\n\n\nLine 3\n"
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
        expected = "Line 2\nLine 3"  # First line becomes header, rest is content
        self.assertEqual(note.content, expected)
        self.assertEqual(note.header, "Line 1")
    
    def test_remove_empty_lines_single_line(self):
        """Single line with surrounding empty lines"""
        content = "\n\nSingle line\n\n"
        note = Note(id=2, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.content, "Single line")
        self.assertEqual(note.header, "")  # Single line, no header
    
    def test_remove_empty_lines_only_empty(self):
        """Content with only empty lines"""
        content = "\n\n\n\n"
        note = Note(id=3, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.content, "")
        self.assertEqual(note.header, "")
    
    def test_remove_empty_lines_with_whitespace(self):
        """Empty lines with whitespace"""
        content = "Header\n  \t  \nContent\n   \nMore content"
        note = Note(id=4, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "Header")
        self.assertEqual(note.content, "Content\nMore content")
    
    def test_explicit_header_with_empty_lines(self):
        """Explicit header should still remove empty lines from content"""
        content = "Line 1\n\nLine 2\n\n"
        note = Note(id=5, timestamp='2025-01-01T10:00:00Z', content=content, header='Custom Header')
        self.assertEqual(note.header, "Custom Header")
        self.assertEqual(note.content, "Line 1\nLine 2")  # Empty lines removed, all content preserved


class TestHeaderContentExclusion(unittest.TestCase):
    """Test that header is excluded from content"""
    
    def test_header_excluded_from_content(self):
        """Header should be excluded from content"""
        content = "Meeting Notes\nDiscuss project\nReview timeline"
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "Meeting Notes")
        self.assertEqual(note.content, "Discuss project\nReview timeline")
    
    def test_single_line_no_exclusion(self):
        """Single line should not be excluded (no header)"""
        content = "Single line note"
        note = Note(id=2, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "")
        self.assertEqual(note.content, "Single line note")
    
    def test_two_lines_becomes_header_and_content(self):
        """Two lines: first becomes header, second becomes content"""
        content = "Header\nContent"
        note = Note(id=3, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "Header")
        self.assertEqual(note.content, "Content")
    
    def test_complex_multiline_with_empty_lines(self):
        """Complex example: empty lines removed, header extracted"""
        content = "\nProject Update\n\nProgress made\n\nNext steps\n\n"
        note = Note(id=4, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "Project Update")
        self.assertEqual(note.content, "Progress made\nNext steps")


class TestTodoExampleWorkflow(unittest.TestCase):
    """Test the exact example from todo.md"""
    
    def test_todo_example_exact_match(self):
        """Test the exact example from todo.md"""
        input_content = "1 on 1\ndiscuss with Roberto progress\nproblem with Mike\n\n"
        
        note = Note(id=1, timestamp="2025-09-22T09:25:05.124720", content=input_content)
        
        # Verify structure matches todo.md example exactly
        self.assertEqual(note.header, "1 on 1")
        self.assertEqual(note.content, "discuss with Roberto progress\nproblem with Mike")
        
        # Verify full dict structure
        note_dict = note.to_dict()
        expected_dict = {
            "id": 1,
            "timestamp": "2025-09-22T09:25:05.124720",
            "content": "discuss with Roberto progress\nproblem with Mike",
            "type": "note",
            "meeting_id": None,
            "context": {},
            "tags": [],
            "todo_id": None,
            "header": "1 on 1"
        }
        
        self.assertEqual(note_dict, expected_dict)


class TestLineProcessorFix(unittest.TestCase):
    """Test fix for note_type attribute error in line processor"""
    
    def setUp(self):
        self.processor = LineProcessor()
        self.original_note = Note(
            id=1, 
            timestamp='2025-01-01T10:00:00Z', 
            content='Original content',
            note_type='note',
            meeting_id='meeting123',
            context={'key': 'value'},
            tags=['tag1', 'tag2'],
            todo_id='todo123'
        )
    
    def test_preserve_note_metadata_no_attribute_error(self):
        """preserve_note_metadata should not throw note_type attribute error"""
        new_content = 'New content'
        try:
            new_note = self.processor.preserve_note_metadata(self.original_note, new_content)
            # Test should pass if no exception is thrown
            self.assertEqual(new_note.content, new_content)
            self.assertEqual(new_note.id, self.original_note.id)
            self.assertEqual(new_note.type, self.original_note.type)
        except AttributeError as e:
            if 'note_type' in str(e):
                self.fail(f"preserve_note_metadata threw note_type AttributeError: {e}")
    
    def test_preserve_all_metadata_fields(self):
        """All metadata fields should be preserved"""
        new_content = 'Updated content'
        new_note = self.processor.preserve_note_metadata(self.original_note, new_content)
        
        self.assertEqual(new_note.id, self.original_note.id)
        self.assertEqual(new_note.timestamp, self.original_note.timestamp)
        self.assertEqual(new_note.type, self.original_note.type)
        self.assertEqual(new_note.meeting_id, self.original_note.meeting_id)
        self.assertEqual(new_note.context, self.original_note.context)
        self.assertEqual(new_note.tags, self.original_note.tags)
        self.assertEqual(new_note.todo_id, self.original_note.todo_id)
        self.assertEqual(new_note.content, new_content)


class TestReviewREPLHeaderDisplay(unittest.TestCase):
    """Test header display in review REPL"""
    
    def setUp(self):
        self.mock_engine = Mock(spec=ReviewEngine)
        self.mock_formatter = Mock()
        self.mock_parser = Mock(spec=ReviewCommandParser)
        self.mock_line_processor = Mock()
        self.repl = ReviewREPL(self.mock_engine, self.mock_formatter, self.mock_parser, self.mock_line_processor)
    
    @patch('builtins.print')
    def test_display_header_for_multi_line_note(self, mock_print):
        """Review REPL should display header for multi-line notes"""
        # Create multi-line note with header
        note = Note(id=1, timestamp='2025-01-01T10:30:00Z', content='Meeting Notes\nDiscussed project timeline\nNext steps defined')
        session = ReviewSession(notes=[note])
        
        self.repl.display_line_context(session, 'Discussed project timeline')
        
        # Verify that print was called with header information
        mock_print.assert_called()
        call_args = str(mock_print.call_args_list)
        self.assertIn("Header: 'Meeting Notes'", call_args, "Should display note header")
    
    @patch('builtins.print')
    def test_no_header_display_for_single_line_note(self, mock_print):
        """Review REPL should not display header section for single-line notes"""
        # Create single-line note (no header)
        note = Note(id=2, timestamp='2025-01-01T10:30:00Z', content='Single line note')
        session = ReviewSession(notes=[note])
        
        self.repl.display_line_context(session, 'Single line note')
        
        # Verify that print was called but without header information
        mock_print.assert_called()
        call_args = str(mock_print.call_args_list)
        self.assertNotIn("Header:", call_args, "Should not display header section for single-line notes")


class TestInvalidCommandHandling(unittest.TestCase):
    """Test that invalid commands don't advance to next line"""
    
    def setUp(self):
        self.parser = ReviewCommandParser()
    
    def test_invalid_command_parsing(self):
        """Invalid commands should be parsed as InvalidCommand"""
        command = self.parser.parse('reemove')  # typo in 'remove'
        self.assertIsInstance(command, InvalidCommand, "Typo should result in InvalidCommand")
    
    def test_invalid_command_error_message(self):
        """Invalid commands should have descriptive error messages"""
        command = self.parser.parse('invalid_command')
        self.assertIsInstance(command, InvalidCommand)
        self.assertIn('invalid_command', command.error_message, "Error message should include the invalid command")


class TestSaveCommandHandling(unittest.TestCase):
    """Test that save command is properly recognized and handled"""
    
    def setUp(self):
        self.parser = ReviewCommandParser()
    
    def test_save_command_parsing(self):
        """Save commands should be parsed as SaveCommand"""
        for cmd in ["save", "s", "SAVE", "S"]:
            with self.subTest(command=cmd):
                command = self.parser.parse(cmd)
                self.assertIsInstance(command, SaveCommand, f"'{cmd}' should result in SaveCommand")
    
    def test_save_command_in_help_text(self):
        """Save command should be documented in help text"""
        help_text = self.parser.get_help_text()
        self.assertIn("save", help_text.lower(), "Help text should mention save command")
        self.assertIn("without exiting", help_text.lower(), "Help should clarify save doesn't exit")


def run_manual_integration_test():
    """Manual integration test to verify end-to-end functionality"""
    print("=== Manual Integration Test ===")
    
    # Test 1: Note creation and header extraction
    print("\n1. Testing note creation with headers:")
    single_note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content='Single line')
    multi_note = Note(id=2, timestamp='2025-01-01T10:00:00Z', content='Header Line\nContent line 1\nContent line 2')
    
    print(f"Single-line note header: '{single_note.header}'")
    print(f"Multi-line note header: '{multi_note.header}'")
    
    # Test 2: Serialization roundtrip
    print("\n2. Testing serialization roundtrip:")
    serialized = multi_note.to_dict()
    restored = Note.from_dict(serialized)
    print(f"Original header: '{multi_note.header}'")
    print(f"Restored header: '{restored.header}'")
    print(f"Headers match: {multi_note.header == restored.header}")
    
    # Test 3: Line processor fix
    print("\n3. Testing line processor metadata preservation:")
    processor = LineProcessor()
    try:
        new_note = processor.preserve_note_metadata(multi_note, "New content")
        print(f"✓ No attribute error thrown")
        print(f"✓ Metadata preserved: type={new_note.type}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    print("\n=== Integration Test Complete ===")


if __name__ == '__main__':
    print("Running automated tests...")
    unittest.main(verbosity=2, exit=False)
    
    print("\n" + "="*50)
    run_manual_integration_test()