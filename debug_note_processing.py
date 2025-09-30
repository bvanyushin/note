#!/usr/bin/env python3

from note_manager.models.note import Note

def test_note_processing():
    print("=== Note Processing Debug ===\n")
    
    # Test case 1: Multi-line with commands
    content1 = "Daily standup\n$track standup\n$track planning"
    print(f"Input: {repr(content1)}")
    
    note1 = Note(1, "2025-09-29T10:00:00", content1)
    print(f"Header: {repr(note1.header)}")
    print(f"Content: {repr(note1.content)}")
    print(f"Is empty after processing: {note1.is_empty_after_processing()}")
    print()
    
    # Test case 2: Content with commands
    content2 = "Meeting notes\n$track meeting\nDiscussed timeline"
    print(f"Input: {repr(content2)}")
    
    note2 = Note(2, "2025-09-29T10:00:00", content2)
    print(f"Header: {repr(note2.header)}")
    print(f"Content: {repr(note2.content)}")
    print(f"Is empty after processing: {note2.is_empty_after_processing()}")
    print()
    
    # Test case 3: Only commands
    content3 = "$track meeting"
    print(f"Input: {repr(content3)}")
    
    note3 = Note(3, "2025-09-29T10:00:00", content3)
    print(f"Header: {repr(note3.header)}")
    print(f"Content: {repr(note3.content)}")
    print(f"Is empty after processing: {note3.is_empty_after_processing()}")
    print()
    
    # Test command extraction
    from note_manager.plugins.command_system import CommandExtractor
    extractor = CommandExtractor()
    
    clean_content, commands = extractor.extract_commands(content1)
    print(f"Command extraction for '{content1}':")
    print(f"  Clean content: {repr(clean_content)}")
    print(f"  Commands: {commands}")

if __name__ == "__main__":
    test_note_processing()