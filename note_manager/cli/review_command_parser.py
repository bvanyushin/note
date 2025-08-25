import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple, Optional


class ReviewCommand(ABC):
    """Base class for review commands"""
    pass


@dataclass
class KeepCommand(ReviewCommand):
    """Keep line unchanged"""
    pass


@dataclass
class EditCommand(ReviewCommand):
    """Edit line content"""
    new_content: str


@dataclass
class RemoveCommand(ReviewCommand):
    """Remove line"""
    pass


@dataclass
class TodoCommand(ReviewCommand):
    """Create todo from line"""
    todo_content: str


@dataclass
class InvalidCommand(ReviewCommand):
    """Invalid command with error message"""
    error_message: str


@dataclass
class HelpCommand(ReviewCommand):
    """Show help message"""
    pass


@dataclass
class QuitCommand(ReviewCommand):
    """Quit review session"""
    pass


@dataclass
class StatusCommand(ReviewCommand):
    """Show current progress"""
    pass


@dataclass
class BackCommand(ReviewCommand):
    """Go back to previous line"""
    pass


class ReviewCommandParser:
    """Parse and validate review REPL commands"""
    
    def parse(self, user_input: str) -> ReviewCommand:
        """Parse user input into a review command"""
        user_input = user_input.strip()
        
        # Empty input or "keep" - default action
        if not user_input or user_input.lower() in ["keep", "k", "next", "n"]:
            return KeepCommand()
        
        # Help commands
        if user_input.lower() in ["help", "h", "?"]:
            return HelpCommand()
        
        # Quit commands
        if user_input.lower() in ["quit", "q", "exit"]:
            return QuitCommand()
        
        # Status/progress commands
        if user_input.lower() in ["status", "progress", "p"]:
            return StatusCommand()
        
        # Back commands
        if user_input.lower() in ["back", "prev", "previous", "b"]:
            return BackCommand()
        
        # Remove commands
        if user_input.lower() in ["remove", "rm", "delete", "del"]:
            return RemoveCommand()
        
        # Edit command
        if user_input.lower().startswith("edit "):
            return self.parse_edit_command(user_input[5:])  # Remove "edit " prefix
        
        # Todo command
        if user_input.lower().startswith("todo "):
            return self.parse_todo_command(user_input[5:])  # Remove "todo " prefix
        
        # Unknown command
        return InvalidCommand(error_message=f"Unknown command: {user_input}")
    
    def parse_edit_command(self, args: str) -> ReviewCommand:
        """Parse edit command arguments"""
        is_valid, content = self.validate_quoted_argument(args, "edit")
        
        if not is_valid:
            return InvalidCommand(error_message=content)  # content contains error message
        
        if not content:
            return InvalidCommand(error_message="Edit content cannot be empty")
        
        return EditCommand(new_content=content)
    
    def parse_todo_command(self, args: str) -> ReviewCommand:
        """Parse todo command arguments"""
        is_valid, content = self.validate_quoted_argument(args, "todo")
        
        if not is_valid:
            return InvalidCommand(error_message=content)  # content contains error message
        
        if not content:
            return InvalidCommand(error_message="Todo content cannot be empty")
        
        return TodoCommand(todo_content=content)
    
    def validate_quoted_argument(self, args: str, command_name: str) -> Tuple[bool, str]:
        """Validate that argument is properly quoted and extract content"""
        args = args.strip()
        
        if not args:
            return False, f"{command_name.capitalize()} command requires quoted argument: {command_name} \"content\""
        
        # Check for proper quoting
        if not (args.startswith('"') and args.endswith('"') and len(args) >= 2):
            return False, f"{command_name.capitalize()} command must be quoted: {command_name} \"new text\""
        
        # Extract content between quotes
        content = args[1:-1]  # Remove surrounding quotes
        
        # Handle escaped quotes
        content = content.replace('\\"', '"')
        
        return True, content
    
    def get_help_text(self) -> str:
        """Get help text for review commands"""
        return """Review Commands:
  keep, k, next, n, [enter]  Keep line unchanged and go to next (default)
  edit "new content"         Replace line with new content
  remove, rm, delete         Remove this line
  todo "task"                Create todo, keep line unchanged
  
Navigation Commands:
  back, prev, b              Go back to previous line
  
Control Commands:
  help, h, ?                 Show this help
  status, progress           Show current progress
  quit, q, exit              Save changes and exit review
  
Notes:
  - Edit and todo commands must use quotes
  - Empty lines can be removed or edited like any other line
  - Use Ctrl+C to interrupt and get save/cancel options"""