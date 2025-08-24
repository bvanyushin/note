import json
import sys
from pathlib import Path
from typing import List, Optional

from .base import StorageBackend
from ..models.note import Note


class JsonStorageBackend(StorageBackend):
    """JSON file storage backend"""
    
    def __init__(self, file_path: Optional[str] = None):
        if file_path is None:
            # Default fallback path (should normally get path from config)
            self.file_path = Path.home() / ".note-app-files" / "notes.json"
        else:
            # Expand ~ to home directory and resolve path
            self.file_path = Path(file_path).expanduser().resolve()
    
    def load_notes(self) -> List[Note]:
        """Load notes from JSON file"""
        if not self.file_path.exists():
            return []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [Note.from_dict(note_data) for note_data in data]
        except (json.JSONDecodeError, IOError, KeyError) as e:
            print(f"Warning: Could not load notes from {self.file_path}: {e}")
            return []
    
    def save_notes(self, notes: List[Note]) -> None:
        """Save notes to JSON file"""
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            
            data = [note.to_dict() for note in notes]
            
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving notes: {e}")
            sys.exit(1)
    
    def get_next_id(self, notes: List[Note]) -> int:
        """Get next available note ID"""
        if not notes:
            return 1
        return max(note.id for note in notes) + 1