from typing import List
from ..models.note import Note


class NoteLineUtils:
    """Utility class for consistent note line operations"""
    
    @staticmethod
    def split_content(note: Note) -> List[str]:
        """Split note content into individual lines"""
        return note.content.split('\n')
    
    @staticmethod
    def count_lines(note: Note) -> int:
        """Count lines in a note"""
        return len(note.content.split('\n'))
    
    @staticmethod
    def count_lines_in_notes(notes: List[Note]) -> int:
        """Count total lines across multiple notes"""
        return sum(NoteLineUtils.count_lines(note) for note in notes)
    
    @staticmethod
    def get_line_at_index(note: Note, line_index: int) -> str:
        """Get specific line from note by index (0-based)"""
        lines = NoteLineUtils.split_content(note)
        if 0 <= line_index < len(lines):
            return lines[line_index]
        return ""
    
    @staticmethod
    def is_line_empty(line: str) -> bool:
        """Check if line is empty or only whitespace"""
        return len(line.strip()) == 0