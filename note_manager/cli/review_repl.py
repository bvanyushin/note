import signal
import sys
from typing import List, Optional

from ..models.note import Note
from ..core.review_engine import ReviewEngine, ReviewSession, CommitResult
from ..core.line_processor import LineProcessor
from ..utils.note_line_utils import NoteLineUtils
from ..formatting.output_formatter import OutputFormatter
from .review_command_parser import (
    ReviewCommandParser, ReviewCommand, KeepCommand, EditCommand, 
    RemoveCommand, TodoCommand, InvalidCommand, HelpCommand, 
    QuitCommand, StatusCommand, BackCommand, SaveCommand
)


class REPLState:
    """REPL session state"""
    
    def __init__(self):
        self.running = True
        self.interrupted = False
        self.show_help = False


class ReviewREPL:
    """Interactive review command processor"""
    
    def __init__(self, review_engine: ReviewEngine, output_formatter: OutputFormatter, command_parser: ReviewCommandParser, line_processor: LineProcessor):
        self.review_engine = review_engine
        self.output_formatter = output_formatter
        self.command_parser = command_parser
        self.line_processor = line_processor
        self.state = REPLState()
        
        # Set up signal handler for Ctrl+C
        signal.signal(signal.SIGINT, self._handle_interrupt)
    
    def run_review_session(self, notes: List[Note]) -> CommitResult:
        """Run complete review session"""
        try:
            # Start review session
            session = self.review_engine.start_review(notes)
            
            # Main review loop
            while self.state.running and session.current_note:
                current_line_content = session.get_current_line_content()
                
                if current_line_content is None:
                    break
                
                # Display current line context
                self.display_line_context(session, current_line_content)
                
                # Get user command
                try:
                    user_input = input("Action> ")
                    self.state.interrupted = False  # Reset interrupt flag
                except (EOFError, KeyboardInterrupt):
                    # Handle Ctrl+D or Ctrl+C during input
                    self._handle_interrupt_during_input(session)
                    continue
                
                # Parse and execute command
                command = self.command_parser.parse(user_input)
                result = self._execute_command(command, session)
                
                # Handle command result
                if not result:
                    continue  # Command like help or status, don't advance
                
                # Advance to next line
                has_next = session.advance_to_next_line()
                if not has_next:
                    print("\n🎉 Review complete!")
                    break
            
            # Commit changes if session completed normally
            if self.state.running and not self.state.interrupted:
                print("\nSaving changes...")
                return self.review_engine.commit_changes()
            else:
                # Session was cancelled
                return CommitResult()
                
        except Exception as e:
            print(f"\n❌ Review session error: {e}")
            return CommitResult(errors=[str(e)])
    
    def display_line_context(self, session: ReviewSession, line_content: str) -> None:
        """Display current line context"""
        current_note = session.current_note
        if not current_note:
            return
        
        # Display header before first line of each note
        if (session.current_line_index == 0 and 
            current_note.header and 
            not getattr(self, '_header_displayed_for_note', {}).get(current_note.id)):
            
            print(f"\n{current_note.header}")
            print("-" * min(len(current_note.header), 50))  # Underline, max 50 chars
            
            # Track that we've shown header for this note
            if not hasattr(self, '_header_displayed_for_note'):
                self._header_displayed_for_note = {}
            self._header_displayed_for_note[current_note.id] = True
        
        lines = NoteLineUtils.split_content(current_note)
        line_number = session.current_line_index + 1
        total_lines_in_note = len(lines)
        
        # Format timestamp for display
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(current_note.timestamp.replace('Z', '+00:00'))
            time_str = dt.strftime('%H:%M')
        except:
            time_str = current_note.timestamp[:5]  # Fallback
        
        # Show progress and line context
        progress = session.processed_lines + 1
        total = session.total_lines
        note_num = session.current_note_index + 1
        total_notes = len(session.notes)
        
        # Format note info with header if available
        note_info = f"Note {note_num} of {total_notes}"
        if current_note.header:
            note_info += f" (Header: '{current_note.header}')"
        note_info += f", from {time_str}"
        
        print(f"\n** Line {line_number} of {total_lines_in_note} ({note_info}) **")
        
        # Display the line content
        if line_content.strip():
            print(line_content)
        else:
            print("[Empty line]")
    
    def show_progress(self, session: ReviewSession) -> None:
        """Show current progress"""
        progress_info = self.review_engine.get_progress_info()
        
        print(f"\nProgress: Line {progress_info['current_line']} of {progress_info['total_lines']} " +
              f"({progress_info['current_line'] * 100 // progress_info['total_lines']}%), " +
              f"Note {progress_info['current_note']} of {progress_info['total_notes']}")
        
        if progress_info['modifications'] > 0 or progress_info['todos_created'] > 0:
            print(f"Changes so far: {progress_info['modifications']} modifications, " +
                  f"{progress_info['todos_created']} todos created")
    
    def _execute_command(self, command: ReviewCommand, session: ReviewSession) -> bool:
        """Execute a review command. Returns True if should advance to next line"""
        
        if isinstance(command, KeepCommand):
            # No action needed, just advance
            return True
        
        elif isinstance(command, EditCommand):
            result = self.review_engine.process_edit_command(command.new_content)
            if result.success:
                if result.message:
                    print(result.message)
                return True
            else:
                print(f"❌ {result.error}")
                return False
        
        elif isinstance(command, RemoveCommand):
            result = self.review_engine.process_remove_command()
            if result.success:
                if result.message:
                    print(result.message)
                return True
            else:
                print(f"❌ {result.error}")
                return False
        
        elif isinstance(command, TodoCommand):
            result = self.review_engine.process_todo_command(command.todo_content)
            if result.success:
                if result.message:
                    print(result.message)
                return True
            else:
                print(f"❌ {result.error}")
                return False
        
        elif isinstance(command, InvalidCommand):
            print(f"❌ {command.error_message}")
            print("Type 'help' for available commands")
            return False
        
        elif isinstance(command, HelpCommand):
            print(self.command_parser.get_help_text())
            return False
        
        elif isinstance(command, StatusCommand):
            self.show_progress(session)
            return False
        
        elif isinstance(command, QuitCommand):
            self._handle_quit_request(session)
            return False
        
        elif isinstance(command, BackCommand):
            result = self.review_engine.process_back_command()
            if result.success:
                if result.message:
                    print(result.message)
                # Return False to stay on current (now previous) line, don't advance
                return False
            else:
                print(f"❌ {result.error}")
                return False
        
        elif isinstance(command, SaveCommand):
            self._handle_save_request()
            return False  # Don't advance to next line
        
        else:
            print("❌ Unknown command type")
            return False
    
    def _handle_quit_request(self, session: ReviewSession) -> None:
        """Handle quit command"""
        progress_info = self.review_engine.get_progress_info()
        
        if progress_info['modifications'] > 0 or progress_info['todos_created'] > 0:
            print(f"\nYou have unsaved changes:")
            print(f"- {progress_info['modifications']} modifications")
            print(f"- {progress_info['todos_created']} todos created")
            print()
            print("Options:")
            print("  s) Save changes and exit")
            print("  c) Cancel changes and exit")
            print("  r) Resume review")
            
            while True:
                try:
                    choice = input("Choice [s/c/r]: ").strip().lower()
                    if choice == 's':
                        print("Saving changes...")
                        self.review_engine.commit_changes()
                        self.state.running = False
                        break
                    elif choice == 'c':
                        print("Cancelling changes...")
                        self.review_engine.cancel_review()
                        self.state.running = False
                        break
                    elif choice == 'r':
                        print("Resuming review...")
                        break
                    else:
                        print("Please choose 's', 'c', or 'r'")
                except (EOFError, KeyboardInterrupt):
                    print("\nResuming review...")
                    break
        else:
            # No changes to save
            self.state.running = False
    
    def _handle_save_request(self) -> None:
        """Handle save command - save changes without exiting"""
        from ..constants.review_constants import ReviewMessages
        
        progress_info = self.review_engine.get_progress_info()
        
        if progress_info['modifications'] > 0 or progress_info['todos_created'] > 0:
            print("Saving changes...")
            try:
                result = self.review_engine.commit_changes()
                if result.errors:
                    print(f"❌ Save failed:")
                    for error in result.errors:
                        print(f"   - {error}")
                else:
                    print(ReviewMessages.CHANGES_SAVED)
                    if result.modified_notes > 0:
                        print(f"   📝 Modified notes: {result.modified_notes}")
                    if result.deleted_notes > 0:
                        print(f"   🗑️  Deleted notes: {result.deleted_notes}")
                    if result.created_todos > 0:
                        print(f"   📋 Created todos: {result.created_todos}")
                    
                    # Start a new session with remaining notes for continued review
                    # We need to get the updated notes from note manager
                    remaining_notes = self._get_remaining_notes_after_save()
                    if remaining_notes:
                        current_session = self.review_engine.current_session
                        # Update session with remaining notes and reset position if needed
                        current_session.notes = remaining_notes
                        # Adjust position if current note was deleted
                        if current_session.current_note_index >= len(remaining_notes):
                            current_session.current_note_index = max(0, len(remaining_notes) - 1)
                            current_session.current_line_index = 0
                        # Clear modifications since we just saved them
                        current_session.modifications.clear()
                        current_session.created_todos.clear()
            except Exception as e:
                print(f"❌ Save error: {e}")
        else:
            print("💾 No changes to save")
    
    def _get_remaining_notes_after_save(self):
        """Get remaining notes after save operation"""
        # This is a simplified approach - in a real implementation,
        # you might want to refresh the notes from storage
        current_session = self.review_engine.current_session
        if current_session:
            return current_session.notes
        return []
    
    def _handle_interrupt(self, signum, frame):
        """Handle Ctrl+C signal"""
        self.state.interrupted = True
        print("\n^C")  # Show that interrupt was received
    
    def _handle_interrupt_during_input(self, session: ReviewSession):
        """Handle interrupt that occurred during input"""
        if self.state.interrupted:
            print("Review interrupted.")
            self._handle_quit_request(session)