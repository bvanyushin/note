from typing import Dict, Any

from .base import TodoProvider, TodoResult


class EmptyTodoProvider(TodoProvider):
    """Placeholder implementation for development"""
    
    def create_todo(self, content: str, context: Dict[str, Any] = None) -> TodoResult:
        """Just print todo for now - placeholder for future integrations"""
        print(f"📋 TODO: {content}")
        
        if context:
            note_id = context.get('source_note_id')
            timestamp = context.get('source_timestamp', '')
            if note_id and timestamp:
                print(f"   (from note {note_id} at {timestamp})")
        
        return TodoResult(
            success=True,
            todo_id=None,
            provider_name=self.get_provider_name(),
            error=None
        )
    
    def is_configured(self) -> bool:
        """Always available for development"""
        return True
    
    def get_provider_name(self) -> str:
        """Get provider name"""
        return "Empty Todo Provider (Development)"