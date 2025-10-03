from dataclasses import dataclass
from typing import List, Tuple, Dict
from abc import ABC, abstractmethod

from ..models.note import Note


@dataclass
class Command:
    """Represents a command extracted from note content"""
    command_type: str
    content: str
    line_number: int


@dataclass
class PluginResult:
    """Result of plugin execution"""
    success: bool
    message: str = ""
    data: dict = None


class CommandExtractor:
    """Extracts commands from note content and returns clean content"""
    
    COMMAND_PREFIXES = {
        '$todo': 'todo',
        '$track': 'track'
    }
    
    def extract_commands(self, content: str) -> Tuple[str, List[Command]]:
        """Extract commands from content and return clean content + commands"""
        if not content:
            return "", []
            
        lines = content.split('\n')
        clean_lines = []
        commands = []
        
        for i, line in enumerate(lines):
            stripped_line = line.strip()
            command_found = False
            
            for prefix, command_type in self.COMMAND_PREFIXES.items():
                if stripped_line.startswith(prefix + ' '):
                    command_content = stripped_line[len(prefix):].strip()
                    if command_content:  # Only add non-empty commands
                        commands.append(Command(command_type, command_content, i))
                    command_found = True
                    break
            
            if not command_found:
                clean_lines.append(line)
        
        return '\n'.join(clean_lines), commands


class NotePlugin(ABC):
    """Base class for note processing plugins"""
    
    @abstractmethod
    def can_handle(self, command: Command) -> bool:
        """Check if this plugin can handle the given command"""
        pass
    
    @abstractmethod
    def execute(self, command: Command, note_context: Note = None) -> PluginResult:
        """Execute the command and return result"""
        pass


class PluginManager:
    """Manages and coordinates plugin execution"""

    _instance = None  # Singleton instance

    def __init__(self):
        self.plugins: List[NotePlugin] = []
        self.command_extractor = CommandExtractor()
        self.help_sections: Dict[str, str] = {}

    @classmethod
    def get_instance(cls) -> 'PluginManager':
        """Get the singleton instance of PluginManager"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def set_instance(cls, instance: 'PluginManager') -> None:
        """Set the singleton instance (used by DI container)"""
        cls._instance = instance
    
    def register_plugin(self, plugin: NotePlugin):
        """Register a plugin with the manager"""
        self.plugins.append(plugin)
        
        # Register plugin help if available
        if hasattr(plugin, 'register_help'):
            plugin.register_help(self)
    
    def register_plugin_help(self, section_name: str, help_text: str):
        """Register help text for a plugin section"""
        self.help_sections[section_name] = help_text
    
    def process_note_content(self, content: str) -> Tuple[str, List[PluginResult]]:
        """Process note content, extract commands, and execute plugins"""
        clean_content, commands = self.command_extractor.extract_commands(content)
        results = []
        
        for command in commands:
            for plugin in self.plugins:
                if plugin.can_handle(command):
                    result = plugin.execute(command)
                    results.append(result)
                    break
        
        return clean_content, results