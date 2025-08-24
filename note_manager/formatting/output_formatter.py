from datetime import timedelta
from typing import List, Dict

from ..models.note import Note


class OutputFormatter:
    """Handles all output formatting"""
    
    @staticmethod
    def format_note_line(note: Note, show_date: bool = True) -> str:
        """Format a single note for display"""
        dt = note.get_datetime()
        content_lines = note.content.split('\n')
        first_line = content_lines[0]
        
        if show_date:
            time_str = dt.strftime('%m-%d %H:%M')
        else:
            time_str = dt.strftime('%H:%M')
        
        result = f"[{time_str}] {first_line}" if show_date else f"{time_str} — {first_line}"
        
        indent = "                " if show_date else "         "
        for line in content_lines[1:]:
            result += f"\n{indent}{line}"
        
        return result
    
    @staticmethod
    def format_note_list(notes: List[Note], title: str) -> str:
        """Format a list of notes"""
        if not notes:
            return f"{title}\n\nNo notes found."
        
        result = f"{title}\n\n"
        for note in notes:
            result += OutputFormatter.format_note_line(note) + "\n"
        
        return result.rstrip()
    
    @staticmethod
    def format_today_notes(notes: List[Note], days_ago: int, target_date) -> str:
        """Format today/yesterday notes"""
        date_str = target_date.strftime('%Y-%m-%d')
        day_name = target_date.strftime('%A')
        
        if days_ago == 0:
            title = f"# Today ({day_name} {date_str})"
        elif days_ago == 1:
            title = f"# Yesterday ({day_name} {date_str})"
        else:
            title = f"# {days_ago} days ago ({day_name} {date_str})"
        
        if not notes:
            return f"{title}\n\n— no notes"
        
        result = f"{title}\n\n"
        for note in notes:
            result += OutputFormatter.format_note_line(note, show_date=False) + "\n"
        
        return result.rstrip()
    
    @staticmethod
    def format_week_notes(notes_by_day: Dict, start_date, end_date, weeks_ago: int) -> str:
        """Format week view with notes grouped by day"""
        start_str = start_date.strftime('%y-%m-%d')
        end_str = end_date.strftime('%y-%m-%d')
        
        if weeks_ago == 0:
            title = f"# Current Week {start_str} — {end_str}"
        elif weeks_ago == 1:
            title = f"# Last Week {start_str} — {end_str}"
        else:
            title = f"# Week {weeks_ago} weeks ago {start_str} — {end_str}"
        
        result = f"{title}\n\n"
        
        current_day = start_date
        for i in range(7):
            day_name = current_day.strftime('%A')
            day_date = current_day.strftime('%m-%d')
            day_notes = notes_by_day.get(current_day.date(), [])
            
            result += f"## {day_name} {day_date}\n"
            
            if not day_notes:
                result += "— no notes\n"
            else:
                for note in day_notes:
                    result += OutputFormatter.format_note_line(note, show_date=False) + "\n"
            
            result += "\n"
            current_day += timedelta(days=1)
        
        return result.rstrip()