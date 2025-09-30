#!/usr/bin/env python3
"""
Test to verify that command-only notes are not stored
"""

import tempfile
import shutil
from note_manager.core.note_manager import NoteManager  
from note_manager.storage.json_storage import JsonStorageBackend

def test_command_only_scenarios():
    print("=== Command-Only Notes Test ===\n")
    
    # Setup
    temp_dir = tempfile.mkdtemp()
    try:
        storage_path = f"{temp_dir}/notes.json"
        storage = JsonStorageBackend(storage_path)
        note_manager = NoteManager(storage)
        
        test_cases = [
            ("$track meeting", "Only track command"),
            ("$track meeting, coding", "Multiple activities"),
            ("\n$track work\n", "Track with empty lines"),
            ("  \n$track meeting\n  ", "Track with whitespace"),
            ("$track meeting\n$track coding", "Multiple track commands"),
            ("\n\n\n", "Only empty lines"),
            ("   \t   ", "Only whitespace"),
        ]
        
        results = []
        
        print("Testing cases that should NOT create notes:")
        for content, description in test_cases:
            result = note_manager.add_note(content)
            results.append((content, description, result))
            status = "✅ SKIPPED" if result is None else "❌ CREATED"
            print(f"  {description}: {status}")
        
        print(f"\nNotes in storage: {len(note_manager.get_recent_notes())}")
        
        # Test cases that SHOULD create notes
        print("\nTesting cases that SHOULD create notes:")
        valid_cases = [
            ("Meeting notes\n$track meeting", "Content + command"),
            ("Daily standup\n$track standup\n$track planning", "Content becomes single-line after commands"),
            ("Sprint review\n$track meeting\nDiscussed feedback\nNext steps", "Content remains multi-line"),
            ("Just a regular note", "Regular note without commands"),
        ]
        
        for content, description in valid_cases:
            result = note_manager.add_note(content)
            status = "✅ CREATED" if result is not None else "❌ SKIPPED"
            print(f"  {description}: {status}")
        
        print(f"\nFinal notes in storage: {len(note_manager.get_recent_notes())}")
        
        # Verify all empty cases were skipped
        empty_results = [r for r in results if r[2] is None]
        created_results = [r for r in results if r[2] is not None]
        
        print(f"\nSummary:")
        print(f"  Command-only cases tested: {len(test_cases)}")
        print(f"  Correctly skipped: {len(empty_results)}")
        print(f"  Incorrectly created: {len(created_results)}")
        print(f"  Valid content cases: {len(valid_cases)}")
        print(f"  Total notes stored: {len(note_manager.get_recent_notes())}")
        
        # Should have exactly 4 notes (the valid cases)
        expected_notes = len(valid_cases)
        actual_notes = len(note_manager.get_recent_notes())
        
        if actual_notes == expected_notes and len(created_results) == 0:
            print("\n🎉 SUCCESS: Command-only notes correctly prevented!")
        else:
            print(f"\n❌ FAILED: Expected {expected_notes} notes, got {actual_notes}")
            
        # Show actual notes
        print(f"\nActual notes stored:")
        for i, note in enumerate(note_manager.get_recent_notes(), 1):
            print(f"  {i}. Header: '{note.header}' | Content: '{note.content[:50]}...'")
            
    finally:
        shutil.rmtree(temp_dir)

if __name__ == "__main__":
    test_command_only_scenarios()