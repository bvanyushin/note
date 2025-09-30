from datetime import datetime, timedelta
from typing import List, Optional

from ..models.note import Note
from ..storage.base import StorageBackend


class NoteManager:
    """Core note management logic, storage-agnostic"""
    
    def __init__(self, storage_backend: StorageBackend):
        self.storage = storage_backend
        self.notes = self.storage.load_notes()
    
    def add_note(self, content: str, note_type: str = "note", timestamp: str = None) -> Optional[int]:
        """Add a new note. Returns note ID if created, None if skipped due to empty content."""
        # Check if note should be created after command processing
        if not Note.should_create_note(content):
            return None
        
        note = Note(
            id=self.storage.get_next_id(self.notes),
            timestamp=timestamp or datetime.now().isoformat(),
            content=content,
            note_type=note_type
        )
        
        # Double-check after note creation (defense in depth)
        if note.is_empty_after_processing():
            return None
        
        self.notes.append(note)
        self.storage.save_notes(self.notes)
        
        return note.id
    
    def get_recent_notes(self, limit: int = 20) -> List[Note]:
        """Get recent notes sorted by timestamp"""
        return sorted(self.notes, key=lambda x: x.timestamp, reverse=True)[:limit]
    
    def search_notes(self, query: str) -> List[Note]:
        """Search notes by content"""
        query_lower = query.lower()
        found = [note for note in self.notes if query_lower in note.content.lower()]
        return sorted(found, key=lambda x: x.timestamp, reverse=True)
    
    def get_notes_for_date(self, target_date) -> List[Note]:
        """Get notes for a specific date"""
        notes_for_date = []
        
        for note in self.notes:
            note_date = note.get_datetime().date()
            if note_date == target_date:
                notes_for_date.append(note)
        
        return sorted(notes_for_date, key=lambda x: x.timestamp)
    
    def get_notes_for_date_range(self, start_date, end_date) -> List[Note]:
        """Get notes for a date range"""
        notes_in_range = []
        
        for note in self.notes:
            note_date = note.get_datetime().date()
            if start_date <= note_date <= end_date:
                notes_in_range.append(note)
        
        return sorted(notes_in_range, key=lambda x: x.timestamp)
    
    def get_note(self, note_id: int) -> Optional[Note]:
        """Get a specific note by ID"""
        for note in self.notes:
            if note.id == note_id:
                return note
        return None
    
    def update_note(self, updated_note: Note) -> bool:
        """Update an existing note"""
        for i, note in enumerate(self.notes):
            if note.id == updated_note.id:
                self.notes[i] = updated_note
                self.storage.save_notes(self.notes)
                return True
        return False
    
    def delete_note(self, note_id: int) -> bool:
        """Delete a note by ID"""
        for i, note in enumerate(self.notes):
            if note.id == note_id:
                del self.notes[i]
                self.storage.save_notes(self.notes)
                return True
        return False
    
    def get_all_notes(self) -> List[Note]:
        """Get all notes"""
        return self.notes.copy()