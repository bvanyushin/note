from abc import ABC, abstractmethod
from typing import List
from ..models.note import Note


class StorageBackend(ABC):
    """Abstract storage backend interface"""
    
    @abstractmethod
    def load_notes(self) -> List[Note]:
        """Load all notes from storage"""
        pass
    
    @abstractmethod
    def save_notes(self, notes: List[Note]) -> None:
        """Save notes to storage"""
        pass
    
    @abstractmethod
    def get_next_id(self, notes: List[Note]) -> int:
        """Get next available note ID"""
        pass