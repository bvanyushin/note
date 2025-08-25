import json
import sys
import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from .base import StorageBackend, TransactionContext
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
    
    def begin_transaction(self) -> TransactionContext:
        """Begin a transaction by creating backup"""
        transaction_id = str(uuid.uuid4())
        backup_path = None
        
        # Create backup if file exists
        if self.file_path.exists():
            backup_path = self.file_path.with_suffix(f'.backup.{transaction_id}')
            try:
                shutil.copy2(self.file_path, backup_path)
            except IOError as e:
                raise RuntimeError(f"Failed to create transaction backup: {e}")
        
        return TransactionContext(transaction_id, backup_path)
    
    def commit_transaction(self, transaction: TransactionContext) -> bool:
        """Commit transaction by removing backup"""
        if not transaction.is_active:
            return False
        
        try:
            # Remove backup file if it exists
            if transaction.backup_data and Path(transaction.backup_data).exists():
                Path(transaction.backup_data).unlink()
            
            transaction.is_active = False
            return True
        except Exception:
            return False
    
    def rollback_transaction(self, transaction: TransactionContext) -> bool:
        """Rollback transaction by restoring from backup"""
        if not transaction.is_active:
            return False
        
        try:
            # Restore from backup if it exists
            if transaction.backup_data and Path(transaction.backup_data).exists():
                shutil.move(transaction.backup_data, self.file_path)
            
            transaction.is_active = False
            return True
        except Exception:
            return False