from abc import ABC, abstractmethod
from typing import List, Any, Optional
from dataclasses import dataclass


@dataclass
class RawMessage:
    """Raw message data from sync provider"""
    content: str
    timestamp: str
    source_type: str  # e.g., "telegram", "slack"


@dataclass
class SyncResult:
    """Result of sync operation"""
    new_messages: List[RawMessage]
    processed_message_ids: List[Any]
    old_message_ids: List[Any]
    unauthorized_attempts: List[dict]
    error: Optional[str]


@dataclass
class CleanupResult:
    """Result of cleanup operation"""
    cleaned_count: int
    remaining_old_ids: List[Any]


class SyncProvider(ABC):
    """Abstract sync interface - enables Telegram, WhatsApp, Slack, etc."""
    
    @abstractmethod
    def sync_incoming(self) -> SyncResult:
        """Pull new notes from external source"""
        pass
    
    @abstractmethod
    def cleanup_processed_messages(self, message_ids: List[Any]) -> CleanupResult:
        """Clean up processed messages if supported"""
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider is properly configured"""
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        """Test connection to external service"""
        pass