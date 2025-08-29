from datetime import datetime, timedelta
from typing import List, Any

from .base import Command
from ..models.note import Note
from ..core.note_manager import NoteManager
from ..core.review_engine import ReviewEngine, CommitResult
from ..core.line_processor import LineProcessor
from ..utils.note_line_utils import NoteLineUtils
from ..cli.review_repl import ReviewREPL
from ..cli.review_command_parser import ReviewCommandParser
from ..formatting.output_formatter import OutputFormatter


class ReviewNotesCommand(Command):
    """Review notes command integration"""
    
    def __init__(self, note_manager: NoteManager, review_engine: ReviewEngine, output_formatter: OutputFormatter, line_processor: LineProcessor):
        self.note_manager = note_manager
        self.review_engine = review_engine
        self.output_formatter = output_formatter
        self.line_processor = line_processor
    
    def execute(self, time_arg: str = "today", **kwargs) -> Any:
        """Execute review command with time parsing"""
        
        # Parse time argument (reuse existing CLI logic)
        base, offset = self.parse_time_modifier(time_arg)
        
        # Get notes for specified time period
        if base == "today":
            notes = self.get_notes_for_day(offset)
            time_description = self.format_time_description("today", offset)
        elif base == "week":
            notes = self.get_notes_for_week(offset)
            time_description = self.format_time_description("week", offset)
        else:
            print(f"❌ Invalid time argument: {time_arg}")
            print("Usage: review [today|week][~N]")
            print("Examples: review today, review today~1, review week~2")
            return
        
        if not notes:
            print(f"No notes found for {time_description}")
            return
        
        # Display review summary
        total_lines = NoteLineUtils.count_lines_in_notes(notes)
        print(f"Starting review of {len(notes)} notes ({total_lines} lines) for {time_description}")
        print("Commands: keep, edit \"text\", remove, todo \"text\", help, quit")
        print("Use Ctrl+C to interrupt with save options")
        print()
        
        # Start REPL review session
        repl = ReviewREPL(self.review_engine, self.output_formatter, ReviewCommandParser(), self.line_processor)
        commit_result = repl.run_review_session(notes)
        
        # Display results
        self.display_review_summary(commit_result)
    
    def parse_time_modifier(self, time_arg: str) -> tuple:
        """Parse time arguments like 'today~3' or 'week~1'"""
        if '~' in time_arg:
            base, modifier = time_arg.split('~', 1)
            try:
                offset = int(modifier)
                return base, offset
            except ValueError:
                print(f"❌ Invalid time modifier: {modifier}. Must be a number.")
                return time_arg, 0
        else:
            return time_arg, 0
    
    def get_notes_for_day(self, days_ago: int) -> List[Note]:
        """Get notes for specific day"""
        target_date = (datetime.now() - timedelta(days=days_ago)).date()
        return self.note_manager.get_notes_for_date(target_date)
    
    def get_notes_for_week(self, weeks_ago: int) -> List[Note]:
        """Get notes for specific week"""
        today = datetime.now()
        days_since_monday = today.weekday()
        start_of_current_week = today - timedelta(days=days_since_monday)
        start_of_target_week = start_of_current_week - timedelta(weeks=weeks_ago)
        end_of_target_week = start_of_target_week + timedelta(days=6)
        
        return self.note_manager.get_notes_for_date_range(
            start_of_target_week.date(), 
            end_of_target_week.date()
        )
    
    def format_time_description(self, base: str, offset: int) -> str:
        """Format time description for display"""
        if base == "today":
            if offset == 0:
                return "today"
            elif offset == 1:
                return "yesterday"
            else:
                return f"{offset} days ago"
        elif base == "week":
            if offset == 0:
                return "this week"
            elif offset == 1:
                return "last week"
            else:
                return f"{offset} weeks ago"
        else:
            return f"{base}~{offset}" if offset > 0 else base
    
    def display_review_summary(self, result: CommitResult) -> None:
        """Display review completion summary"""
        if result.errors:
            print(f"\n❌ Review completed with errors:")
            for error in result.errors:
                print(f"   - {error}")
            return
        
        if result.modified_notes == 0 and result.created_todos == 0 and result.deleted_notes == 0:
            print("\n✅ Review complete! No changes made.")
            return
        
        print(f"\n✅ Review complete!")
        
        if result.modified_notes > 0:
            print(f"   📝 Modified notes: {result.modified_notes}")
        
        if result.deleted_notes > 0:
            print(f"   🗑️  Deleted notes: {result.deleted_notes} (all lines removed)")
        
        if result.removed_lines > 0:
            print(f"   ❌ Removed lines: {result.removed_lines}")
        
        if result.created_todos > 0:
            print(f"   📋 Created todos: {result.created_todos}")
    
    def get_description(self) -> str:
        """Get command description"""
        return "Review and edit notes line by line"