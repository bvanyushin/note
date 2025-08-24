from abc import ABC, abstractmethod
from typing import Any, Dict


class Command(ABC):
    """Abstract base class for all commands"""
    
    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """Execute the command with given parameters"""
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        """Get command description for help text"""
        pass


class CommandRegistry:
    """Registry to manage available commands"""
    
    def __init__(self):
        self._commands: Dict[str, Command] = {}
    
    def register(self, name: str, command: Command):
        """Register a command with a name"""
        self._commands[name] = command
    
    def get(self, name: str) -> Command:
        """Get a command by name"""
        if name not in self._commands:
            raise ValueError(f"Unknown command: {name}")
        return self._commands[name]
    
    def list_commands(self) -> Dict[str, str]:
        """Get all commands with their descriptions"""
        return {name: cmd.get_description() for name, cmd in self._commands.items()}
    
    def execute(self, name: str, **kwargs) -> Any:
        """Execute a command by name"""
        command = self.get(name)
        return command.execute(**kwargs)