from .command_system import NotePlugin, Command, PluginResult
from ..models.note import Note


class TodoPlugin(NotePlugin):
    """Plugin for handling $todo commands - stub implementation"""
    
    def can_handle(self, command: Command) -> bool:
        """Check if this plugin can handle the given command"""
        return command.command_type == 'todo'
    
    def execute(self, command: Command, note_context: Note = None) -> PluginResult:
        """Execute the todo command - stub implementation"""
        return PluginResult(
            success=True,
            message=f"Todo stub: {command.content}",
            data={'task': command.content}
        )