from datetime import datetime
from typing import List, Dict, Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..plugins.command_system import PluginResult


class Note:
    """Note data model"""
    def __init__(self, id: int, timestamp: str, content: str, 
                 note_type: str = "note", meeting_id: Optional[str] = None,
                 context: Optional[Dict] = None, tags: Optional[List[str]] = None,
                 todo_id: Optional[str] = None, header: Optional[str] = None):
        self.id = id
        self.timestamp = timestamp
        self.type = note_type
        self.meeting_id = meeting_id
        self.context = context or {}
        self.tags = tags or []
        self.todo_id = todo_id
        
        # Process content: extract commands first, then header
        self.plugin_results: List['PluginResult'] = []
        processed_content = self._process_commands(content)
        
        # Process content and extract header
        if header is not None:
            # Explicit header provided - just remove empty lines from content
            self.content = self._remove_empty_lines(processed_content)
            self.header = header
        else:
            # Auto-extract header and process content
            self.content, self.header = self._process_content_and_header(processed_content)
    
    def _remove_empty_lines(self, content: str) -> str:
        """Remove empty lines from content"""
        if not content:
            return ""
        lines = content.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]
        return '\n'.join(non_empty_lines)
    
    def _process_content_and_header(self, content: str) -> tuple[str, str]:
        """Process content: remove empty lines, extract header, exclude header from content"""
        # Step 1: Remove empty lines
        cleaned_content = self._remove_empty_lines(content)
        
        if not cleaned_content:
            return "", ""  # Empty content, no header
        
        lines = cleaned_content.split('\n')
        
        if len(lines) <= 1:
            return cleaned_content, ""  # Single line, no header
        
        # Step 2: Extract header (first line)
        header = lines[0].strip()
        
        # Step 3: Content excludes header line
        content_without_header = '\n'.join(lines[1:])
        
        return content_without_header, header
    
    def _process_commands(self, content: str) -> str:
        """Extract commands from content (execution happens later via execute_commands)"""
        try:
            from ..plugins.command_system import PluginManager, CommandExtractor

            # Get the global plugin manager singleton instance
            plugin_manager = PluginManager.get_instance()

            # Only extract commands during construction, don't execute yet
            clean_content, commands = plugin_manager.command_extractor.extract_commands(content)

            # Store commands for later execution
            self._pending_commands = commands

            return clean_content
        except ImportError:
            # Graceful fallback if plugin system not available
            return content

    def execute_commands(self) -> None:
        """Execute pending commands (must be called after Note is fully constructed)"""
        if not hasattr(self, '_pending_commands') or not self._pending_commands:
            return

        try:
            from ..plugins.command_system import PluginManager

            plugin_manager = PluginManager.get_instance()
            results = []

            for command in self._pending_commands:
                for plugin in plugin_manager.plugins:
                    if plugin.can_handle(command):
                        result = plugin.execute(command, note_context=self)
                        results.append(result)
                        break

            self.plugin_results = results
        except ImportError:
            pass
    
    def _extract_header(self) -> str:
        """Legacy method - kept for backward compatibility if needed"""
        if not self.content:
            return ""
        lines = self.content.split('\n')
        if len(lines) <= 1:
            return ""  # No header for single-line notes
        first_line = lines[0].strip()
        if not first_line:
            return ""  # No header if first line is empty/whitespace
        return first_line
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert note to dictionary"""
        return {
            'id': self.id,
            'timestamp': self.timestamp,
            'content': self.content,
            'type': self.type,
            'meeting_id': self.meeting_id,
            'context': self.context,
            'tags': self.tags,
            'todo_id': self.todo_id,
            'header': self.header
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Note':
        """Create note from dictionary"""
        return cls(
            id=data['id'],
            timestamp=data['timestamp'],
            content=data['content'],
            note_type=data.get('type', 'note'),
            meeting_id=data.get('meeting_id'),
            context=data.get('context', {}),
            tags=data.get('tags', []),
            todo_id=data.get('todo_id'),
            header=data.get('header')
        )
    
    def get_datetime(self) -> datetime:
        """Get datetime object from timestamp"""
        return datetime.fromisoformat(self.timestamp)
    
    def is_empty_after_processing(self) -> bool:
        """Check if note is empty after command processing and header extraction"""
        # Note is empty if both content and header are empty
        return not self.content.strip() and not self.header.strip()
    
    @classmethod 
    def should_create_note(cls, content: str) -> bool:
        """Check if note should be created based on content after command processing"""
        # Extract commands to see what content remains
        try:
            from ..plugins.command_system import CommandExtractor
            extractor = CommandExtractor()
            clean_content, _ = extractor.extract_commands(content)
            
            # Remove empty lines and check if anything meaningful remains
            if not clean_content:
                return False
            
            lines = clean_content.split('\n')
            non_empty_lines = [line for line in lines if line.strip()]
            
            # Create note if there's any content OR if there will be a header
            # (multi-line content creates header from first line)
            if len(non_empty_lines) == 0:
                return False
            elif len(non_empty_lines) == 1:
                # Single line - no header, just content
                return True
            else:
                # Multi-line - first line becomes header, rest is content
                # Create note even if content is empty but header exists
                return True
            
        except ImportError:
            # Fallback if plugin system not available
            return bool(content.strip())