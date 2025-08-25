from typing import Dict, Any

from .base import TodoProvider
from .empty_todo_provider import EmptyTodoProvider


class TodoFactory:
    """Factory for creating todo providers"""
    
    @staticmethod
    def create_provider(config: Dict[str, Any]) -> TodoProvider:
        """Create todo provider based on configuration"""
        todo_config = config.get("todo", {})
        provider_type = todo_config.get("provider", "empty")
        
        if provider_type == "empty":
            return EmptyTodoProvider()
        elif provider_type == "todoist":
            # Future implementation
            raise ValueError("Todoist provider not yet implemented")
        elif provider_type == "things":
            # Future implementation  
            raise ValueError("Things provider not yet implemented")
        else:
            raise ValueError(f"Unknown todo provider: {provider_type}")