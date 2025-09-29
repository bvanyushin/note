#!/usr/bin/env python3
"""
Test the exact example from todo.md to verify implementation works correctly.
"""

import sys
sys.path.insert(0, '.')

from note_manager.models.note import Note

def test_todo_example():
    """Test the exact example from todo.md"""
    print("Testing todo.md example...")
    
    # Input from todo.md
    input_content = "1 on 1\ndiscuss with Roberto progress\nproblem with Mike\n\n"
    
    # Create note
    note = Note(id=1, timestamp="2025-09-22T09:25:05.124720", content=input_content)
    
    print(f"Input content: {repr(input_content)}")
    print(f"Note header: {repr(note.header)}")
    print(f"Note content: {repr(note.content)}")
    
    # Check expected results
    assert note.header == "1 on 1", f"Expected header '1 on 1', got '{note.header}'"
    assert note.content == "discuss with Roberto progress\nproblem with Mike", f"Expected content without header, got '{note.content}'"
    
    # Check full dict structure
    note_dict = note.to_dict()
    print(f"Full note dict:")
    print(f"  id: {note_dict['id']}")
    print(f"  timestamp: {note_dict['timestamp']}")  
    print(f"  content: {repr(note_dict['content'])}")
    print(f"  header: {repr(note_dict['header'])}")
    print(f"  type: {note_dict['type']}")
    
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
    
    assert note_dict == expected_dict, "Full dict structure doesn't match expected"
    
    print("✅ Todo.md example works perfectly!")
    return True

if __name__ == '__main__':
    test_todo_example()