import uuid
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime

from ..models.note import Note
from ..core.note_manager import NoteManager
from ..todo.base import TodoProvider, TodoContext
from .line_processor import LineProcessor, LineModification, ReviewAction


@dataclass
class TodoCreation:
    """Represents a todo created during review"""
    content: str
    source_note_id: int
    source_line_index: int
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ReviewSession:
    """Stateful review session data"""
    notes: List[Note]
    current_note_index: int = 0
    current_line_index: int = 0
    modifications: List[LineModification] = field(default_factory=list)
    created_todos: List[TodoCreation] = field(default_factory=list)
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    @property
    def current_note(self) -> Optional[Note]:
        """Get current note being reviewed"""
        if 0 <= self.current_note_index < len(self.notes):
            return self.notes[self.current_note_index]
        return None
    
    @property
    def total_lines(self) -> int:
        """Total lines across all notes"""
        return sum(len(note.content.split('\n')) for note in self.notes)
    
    @property
    def processed_lines(self) -> int:
        """Number of lines processed so far"""
        processed = 0
        for i, note in enumerate(self.notes):
            note_lines = len(note.content.split('\n'))
            if i < self.current_note_index:
                processed += note_lines
            elif i == self.current_note_index:
                processed += self.current_line_index
            else:
                break
        return processed
    
    def advance_to_next_line(self) -> bool:
        """Advance to next line, returns False if no more lines"""
        if not self.current_note:
            return False
        
        current_lines = self.current_note.content.split('\n')
        
        # Move to next line in current note
        if self.current_line_index < len(current_lines) - 1:
            self.current_line_index += 1
            return True
        
        # Move to next note
        if self.current_note_index < len(self.notes) - 1:
            self.current_note_index += 1
            self.current_line_index = 0
            return True
        
        # No more lines
        return False
    
    def go_back_to_previous_line(self) -> bool:
        """Go back to previous line, returns False if already at first line"""
        # If at first line of current note, go to last line of previous note
        if self.current_line_index == 0:
            if self.current_note_index > 0:
                self.current_note_index -= 1
                # Get last line of previous note
                prev_note = self.notes[self.current_note_index]
                prev_lines = prev_note.content.split('\n')
                self.current_line_index = len(prev_lines) - 1
                return True
            else:
                # Already at first line of first note
                return False
        else:
            # Move to previous line in current note
            self.current_line_index -= 1
            return True
    
    def get_current_line_content(self) -> Optional[str]:
        """Get current line content"""
        if not self.current_note:
            return None
        
        lines = self.current_note.content.split('\n')
        if 0 <= self.current_line_index < len(lines):
            return lines[self.current_line_index]
        
        return None


@dataclass
class ReviewResult:
    """Result of a review command"""
    success: bool
    error: Optional[str] = None
    continue_session: bool = True
    message: Optional[str] = None


@dataclass
class CommitResult:
    """Result of committing review changes"""
    modified_notes: int = 0
    removed_lines: int = 0
    created_todos: int = 0
    deleted_notes: int = 0
    errors: List[str] = field(default_factory=list)


class ReviewEngine:
    """Core review session management and business logic"""
    
    def __init__(self, note_manager: NoteManager, todo_provider: TodoProvider, line_processor: LineProcessor):
        self.note_manager = note_manager
        self.todo_provider = todo_provider
        self.line_processor = line_processor
        self.current_session: Optional[ReviewSession] = None
    
    def start_review(self, notes: List[Note]) -> ReviewSession:
        """Start a new review session"""
        if not notes:
            raise ValueError("Cannot start review with empty note list")
        
        self.current_session = ReviewSession(notes=notes.copy())
        return self.current_session
    
    def process_keep_command(self) -> ReviewResult:
        """Process keep command - no changes needed"""
        return ReviewResult(success=True, continue_session=True)
    
    def process_edit_command(self, new_content: str) -> ReviewResult:
        """Process edit command"""
        if not self.current_session or not self.current_session.current_note:
            return ReviewResult(success=False, error="No active review session")
        
        if not new_content:
            return ReviewResult(success=False, error="Edit content cannot be empty")
        
        current_note = self.current_session.current_note
        current_line = self.current_session.get_current_line_content()
        
        # Add modification
        modification = LineModification(
            note_id=current_note.id,
            line_index=self.current_session.current_line_index,
            action=ReviewAction.EDIT,
            new_content=new_content,
            original_content=current_line or ""
        )
        
        self.current_session.modifications.append(modification)
        
        return ReviewResult(success=True, continue_session=True, message="✓ Line updated")
    
    def process_remove_command(self) -> ReviewResult:
        """Process remove command"""
        if not self.current_session or not self.current_session.current_note:
            return ReviewResult(success=False, error="No active review session")
        
        current_note = self.current_session.current_note
        current_line = self.current_session.get_current_line_content()
        
        # Add modification
        modification = LineModification(
            note_id=current_note.id,
            line_index=self.current_session.current_line_index,
            action=ReviewAction.REMOVE,
            original_content=current_line or ""
        )
        
        self.current_session.modifications.append(modification)
        
        return ReviewResult(success=True, continue_session=True, message="✓ Line removed")
    
    def process_todo_command(self, todo_content: str) -> ReviewResult:
        """Process todo creation command"""
        if not self.current_session or not self.current_session.current_note:
            return ReviewResult(success=False, error="No active review session")
        
        if not todo_content:
            return ReviewResult(success=False, error="Todo content cannot be empty")
        
        current_note = self.current_session.current_note
        current_line = self.current_session.get_current_line_content()
        
        # Create context for todo
        context = {
            'source_note_id': current_note.id,
            'source_line_content': current_line or "",
            'source_timestamp': current_note.timestamp,
            'review_session_id': self.current_session.session_id
        }
        
        # Create todo through provider
        result = self.todo_provider.create_todo(todo_content, context)
        
        if result.success:
            # Track todo creation
            todo_creation = TodoCreation(
                content=todo_content,
                source_note_id=current_note.id,
                source_line_index=self.current_session.current_line_index,
                context=context
            )
            self.current_session.created_todos.append(todo_creation)
            
            return ReviewResult(
                success=True, 
                continue_session=True,
                message=f"✓ Todo created: \"{todo_content}\""
            )
        else:
            return ReviewResult(
                success=False,
                error=f"Failed to create todo: {result.error}"
            )
    
    def process_back_command(self) -> ReviewResult:
        """Process back to previous line command"""
        if not self.current_session:
            return ReviewResult(success=False, error="No active review session")
        
        if self.current_session.go_back_to_previous_line():
            return ReviewResult(
                success=True, 
                continue_session=True,
                message="← Back to previous line"
            )
        else:
            return ReviewResult(
                success=False,
                error="Already at the first line",
                continue_session=True
            )
    
    def commit_changes(self) -> CommitResult:
        """Commit all review changes"""
        if not self.current_session:
            return CommitResult(errors=["No active review session"])
        
        result = CommitResult()
        
        try:
            with self.note_manager.storage.transaction():
                # Group modifications by note
                modifications_by_note = {}
                for mod in self.current_session.modifications:
                    if mod.note_id not in modifications_by_note:
                        modifications_by_note[mod.note_id] = []
                    modifications_by_note[mod.note_id].append(mod)
                
                # Apply modifications to each note
                notes_to_delete = []
                for note_id, modifications in modifications_by_note.items():
                    note = self.note_manager.get_note(note_id)
                    if not note:
                        result.errors.append(f"Note {note_id} not found")
                        continue
                    
                    # Check if note would be empty after modifications
                    if self.line_processor.is_note_empty_after_modifications(note, modifications):
                        notes_to_delete.append(note_id)
                        continue
                    
                    # Apply modifications
                    try:
                        updated_note = self.line_processor.apply_modifications(note, modifications)
                        if self.note_manager.update_note(updated_note):
                            result.modified_notes += 1
                            # Count removed lines
                            result.removed_lines += sum(1 for m in modifications if m.action == ReviewAction.REMOVE)
                        else:
                            result.errors.append(f"Failed to update note {note_id}")
                    except Exception as e:
                        result.errors.append(f"Error updating note {note_id}: {str(e)}")
                
                # Delete empty notes
                for note_id in notes_to_delete:
                    if self.note_manager.delete_note(note_id):
                        result.deleted_notes += 1
                        # Count all lines that were in the deleted note
                        note_mods = [m for m in self.current_session.modifications if m.note_id == note_id]
                        result.removed_lines += len([m for m in note_mods if m.action == ReviewAction.REMOVE])
                    else:
                        result.errors.append(f"Failed to delete empty note {note_id}")
                
                # Count created todos
                result.created_todos = len(self.current_session.created_todos)
                
        except Exception as e:
            result.errors.append(f"Transaction failed: {str(e)}")
        
        return result
    
    def cancel_review(self) -> None:
        """Cancel current review session"""
        self.current_session = None
    
    def get_progress_info(self) -> Dict[str, Any]:
        """Get current progress information"""
        if not self.current_session:
            return {}
        
        return {
            'current_line': self.current_session.processed_lines + 1,
            'total_lines': self.current_session.total_lines,
            'current_note': self.current_session.current_note_index + 1,
            'total_notes': len(self.current_session.notes),
            'modifications': len(self.current_session.modifications),
            'todos_created': len(self.current_session.created_todos)
        }