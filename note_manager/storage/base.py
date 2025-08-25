from abc import ABC, abstractmethod
from typing import List, Optional, Any
from contextlib import contextmanager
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
    
    @abstractmethod
    def begin_transaction(self) -> 'TransactionContext':
        """Begin a storage transaction"""
        pass
    
    @abstractmethod
    def commit_transaction(self, transaction: 'TransactionContext') -> bool:
        """Commit a transaction"""
        pass
    
    @abstractmethod
    def rollback_transaction(self, transaction: 'TransactionContext') -> bool:
        """Rollback a transaction"""
        pass
    
    @contextmanager
    def transaction(self):
        """Context manager for transactions"""
        tx = self.begin_transaction()
        try:
            yield tx
            if not self.commit_transaction(tx):
                raise RuntimeError("Transaction commit failed")
        except Exception:
            self.rollback_transaction(tx)
            raise


class TransactionContext:
    """Context for storage transactions"""
    
    def __init__(self, transaction_id: str, backup_data: Any = None):
        self.transaction_id = transaction_id
        self.backup_data = backup_data
        self.is_active = True