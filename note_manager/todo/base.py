from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class TodoResult:
    """Result of a todo creation operation"""
    success: bool
    todo_id: Optional[str] = None
    provider_name: str = ""
    error: Optional[str] = None


@dataclass
class TodoContext:
    """Context information for todo creation"""
    source_note_id: int
    source_line_content: str
    source_timestamp: str
    review_session_id: str


class TodoProvider(ABC):
    """Abstract todo manager interface"""
    
    @abstractmethod
    def create_todo(self, content: str, context: Dict[str, Any] = None) -> TodoResult:
        """Create a todo item"""
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider is properly configured"""
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        """Get provider name"""
        pass