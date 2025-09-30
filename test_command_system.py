#!/usr/bin/env python3

from note_manager.models.note import Note
from note_manager.plugins.command_system import CommandExtractor, PluginManager
from note_manager.plugins.todo_plugin import TodoPlugin
from note_manager.plugins.time_plugin import TimeTrackingPlugin

def test_command_extraction():
    """Test the command extraction functionality"""
    print("=== Testing Command System ===\n")
    
    # Test your example
    content = """weekly sync
backend is ready
$todo ping designers on Thursday
$track meeting
frontend should be ready on saturday"""
    
    print("Input content:")
    print(repr(content))
    print()
    
    # Test command extractor directly
    extractor = CommandExtractor()
    clean_content, commands = extractor.extract_commands(content)
    
    print("Clean content after command extraction:")
    print(repr(clean_content))
    print()
    
    print("Extracted commands:")
    for i, cmd in enumerate(commands):
        print(f"  {i+1}. Type: {cmd.command_type}, Content: '{cmd.content}', Line: {cmd.line_number}")
    print()
    
    # Test with plugin manager
    plugin_manager = PluginManager()
    plugin_manager.register_plugin(TodoPlugin())
    plugin_manager.register_plugin(TimeTrackingPlugin())
    
    processed_content, results = plugin_manager.process_note_content(content)
    
    print("Plugin execution results:")
    for i, result in enumerate(results):
        print(f"  {i+1}. Success: {result.success}, Message: '{result.message}', Data: {result.data}")
    print()
    
    # Test Note creation with command processing
    print("=== Testing Note Creation ===")
    note = Note(id=1, timestamp="2025-09-29T10:00:00", content=content)
    
    print(f"Note header: '{note.header}'")
    print(f"Note content: {repr(note.content)}")
    print(f"Plugin results: {len(note.plugin_results)} results")
    for i, result in enumerate(note.plugin_results):
        print(f"  {i+1}. {result.message}")

if __name__ == "__main__":
    test_command_extraction()