import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple, Optional

from ..constants.review_constants import ReviewCommands, ReviewMessages, ReviewHelpText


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


@dataclass
class SaveCommand(ReviewCommand):
    """Save changes without exiting"""
    pass


class ReviewCommandParser:
    """Parse and validate review REPL commands"""
    
    def parse(self, user_input: str) -> ReviewCommand:
        """Parse user input into a review command"""
        user_input = user_input.strip()
        
        # Empty input or "keep" - default action
        if not user_input or user_input.lower() in ReviewCommands.KEEP:
            return KeepCommand()
        
        # Help commands
        if user_input.lower() in ReviewCommands.HELP:
            return HelpCommand()
        
        # Quit commands
        if user_input.lower() in ReviewCommands.QUIT:
            return QuitCommand()
        
        # Status/progress commands
        if user_input.lower() in ReviewCommands.STATUS:
            return StatusCommand()
        
        # Back commands
        if user_input.lower() in ReviewCommands.BACK:
            return BackCommand()
        
        # Save commands
        if user_input.lower() in ReviewCommands.SAVE:
            return SaveCommand()
        
        # Remove commands
        if user_input.lower() in ReviewCommands.REMOVE:
            return RemoveCommand()
        
        # Edit command
        if user_input.lower().startswith(ReviewCommands.EDIT_PREFIX):
            return self.parse_edit_command(user_input[len(ReviewCommands.EDIT_PREFIX):])
        
        # Todo command
        if user_input.lower().startswith(ReviewCommands.TODO_PREFIX):
            return self.parse_todo_command(user_input[len(ReviewCommands.TODO_PREFIX):])
        
        # Unknown command
        return InvalidCommand(error_message=ReviewMessages.UNKNOWN_COMMAND.format(user_input))
    
    def parse_edit_command(self, args: str) -> ReviewCommand:
        """Parse edit command arguments"""
        is_valid, content = self.validate_quoted_argument(args, "edit")
        
        if not is_valid:
            return InvalidCommand(error_message=content)  # content contains error message
        
        if not content:
            return InvalidCommand(error_message=ReviewMessages.EMPTY_EDIT_CONTENT)
        
        return EditCommand(new_content=content)
    
    def parse_todo_command(self, args: str) -> ReviewCommand:
        """Parse todo command arguments"""
        is_valid, content = self.validate_quoted_argument(args, "todo")
        
        if not is_valid:
            return InvalidCommand(error_message=content)  # content contains error message
        
        if not content:
            return InvalidCommand(error_message=ReviewMessages.EMPTY_TODO_CONTENT)
        
        return TodoCommand(todo_content=content)
    
    def validate_quoted_argument(self, args: str, command_name: str) -> Tuple[bool, str]:
        """Validate that argument is properly quoted and extract content"""
        args = args.strip()
        
        if not args:
            if command_name == "edit":
                return False, ReviewMessages.EDIT_REQUIRES_ARGUMENT
            else:  # todo
                return False, ReviewMessages.TODO_REQUIRES_ARGUMENT
        
        # Check for proper quoting
        if not (args.startswith('"') and args.endswith('"') and len(args) >= 2):
            if command_name == "edit":
                return False, ReviewMessages.EDIT_REQUIRES_QUOTES
            else:  # todo
                return False, ReviewMessages.TODO_REQUIRES_QUOTES
        
        # Extract content between quotes
        content = args[1:-1]  # Remove surrounding quotes
        
        # Handle escaped quotes
        content = content.replace('\\"', '"')
        
        return True, content
    
    def get_help_text(self) -> str:
        """Get help text for review commands"""
        return ReviewHelpText.FULL_HELP