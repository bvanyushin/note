from dataclasses import dataclass
from typing import List
from enum import Enum

from ..models.note import Note
from ..utils.note_line_utils import NoteLineUtils


class ReviewAction(Enum):
    """Actions that can be performed on lines"""
    KEEP = "keep"
    EDIT = "edit"
    REMOVE = "remove"


@dataclass
class LineModification:
    """Represents a modification to a line in a note"""
    note_id: int
    line_index: int
    action: ReviewAction
    new_content: str = None
    original_content: str = ""


@dataclass
class LineInfo:
    """Information about a line in context"""
    content: str
    line_number: int  # 1-based line number within the note
    note_id: int
    note_timestamp: str
    is_empty: bool


class LineProcessor:
    """Handle note content modification operations"""
    
    def __init__(self):
        """Initialize line processor"""
        pass
    
    def split_note_into_lines(self, note: Note) -> List[str]:
        """Split note content into individual lines"""
        return NoteLineUtils.split_content(note)
    
    def create_line_info(self, note: Note, line_index: int, line_content: str) -> LineInfo:
        """Create line info for a specific line"""
        return LineInfo(
            content=line_content,
            line_number=line_index + 1,  # Convert to 1-based
            note_id=note.id,
            note_timestamp=note.timestamp,
            is_empty=NoteLineUtils.is_line_empty(line_content)
        )
    
    def apply_modifications(self, note: Note, modifications: List[LineModification]) -> Note:
        """Apply line modifications to a note"""
        # Get current lines
        lines = NoteLineUtils.split_content(note)
        
        # Sort modifications by line index in reverse order to avoid index shifting
        sorted_modifications = sorted(
            [m for m in modifications if m.note_id == note.id],
            key=lambda x: x.line_index,
            reverse=True
        )
        
        # Apply modifications
        for mod in sorted_modifications:
            if mod.line_index < len(lines):
                if mod.action == ReviewAction.REMOVE:
                    del lines[mod.line_index]
                elif mod.action == ReviewAction.EDIT:
                    lines[mod.line_index] = mod.new_content
                # KEEP action requires no change
        
        # Create new note with modified content
        new_content = '\n'.join(lines)
        
        # Return new note with same metadata but updated content
        return self.preserve_note_metadata(note, new_content)
    
    def validate_line_modifications(self, modifications: List[LineModification]) -> List[str]:
        """Validate line modifications and return list of errors"""
        errors = []
        
        for mod in modifications:
            if mod.action == ReviewAction.EDIT and not mod.new_content:
                errors.append(f"Edit modification for note {mod.note_id}, line {mod.line_index + 1} has empty content")
            
            if mod.line_index < 0:
                errors.append(f"Invalid line index {mod.line_index} for note {mod.note_id}")
        
        return errors
    
    def preserve_note_metadata(self, original: Note, new_content: str) -> Note:
        """Create new note preserving original metadata but with new content"""
        return Note(
            id=original.id,
            timestamp=original.timestamp,
            content=new_content,
            note_type=original.type,
            meeting_id=original.meeting_id,
            context=original.context,
            tags=original.tags,
            todo_id=original.todo_id
        )
    
    def is_note_empty_after_modifications(self, note: Note, modifications: List[LineModification]) -> bool:
        """Check if note would be empty after applying modifications"""
        lines = NoteLineUtils.split_content(note)
        note_modifications = [m for m in modifications if m.note_id == note.id]
        
        # Count lines that would remain after removals
        remove_indices = {m.line_index for m in note_modifications if m.action == ReviewAction.REMOVE}
        remaining_lines = [line for i, line in enumerate(lines) if i not in remove_indices]
        
        # Check if all remaining lines are empty or whitespace
        return all(NoteLineUtils.is_line_empty(line) for line in remaining_lines)