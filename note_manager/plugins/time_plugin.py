from datetime import datetime
from typing import Optional

from .command_system import NotePlugin, Command, PluginResult
from ..models.note import Note
from ..services.time_tracking_service import TimeTrackingService


class TimeTrackingPlugin(NotePlugin):
    """Plugin for handling $track commands"""
    
    def __init__(self, time_service: Optional[TimeTrackingService] = None):
        """Initialize with time tracking service"""
        self.time_service = time_service
    
    def can_handle(self, command: Command) -> bool:
        """Check if this plugin can handle the given command"""
        return command.command_type == 'track'
    
    def execute(self, command: Command, note_context: Note = None) -> PluginResult:
        """Execute the track command"""
        if not self.time_service:
            return PluginResult(
                success=False,
                message="Time tracking service not configured"
            )
        
        try:
            # Parse activities from comma-separated string
            activities = [activity.strip() for activity in command.content.split(',')]
            activities = [activity for activity in activities if activity]  # Remove empty
            
            if not activities:
                return PluginResult(
                    success=False,
                    message="No activities specified in track command"
                )
            
            # Use note timestamp as end time
            if not note_context:
                end_time = datetime.now()
            else:
                end_time = note_context.get_datetime()
            
            # Track activities
            entries = self.time_service.track_activities(
                activities=activities,
                end_time=end_time,
                note_id=note_context.id if note_context else 0
            )
            
            if not entries:
                return PluginResult(
                    success=True,
                    message="No time entries created (outside tracking window)",
                    data={'activities': activities, 'entries_created': 0}
                )
            
            # Format result message
            total_minutes = sum(entry.duration_minutes for entry in entries)
            activity_summary = ', '.join([f"{entry.activity} ({entry.duration_minutes}min)" for entry in entries])
            
            return PluginResult(
                success=True,
                message=f"Tracked {total_minutes}min: {activity_summary}",
                data={
                    'activities': activities,
                    'entries_created': len(entries),
                    'total_minutes': total_minutes
                }
            )
            
        except Exception as e:
            return PluginResult(
                success=False,
                message=f"Time tracking failed: {str(e)}"
            )
    
    def register_help(self, plugin_manager):
        """Register help text for time tracking commands"""
        help_text = """  note track "activity"            Track single activity now
  note track "meeting, coding"     Track multiple activities now
  note track today                 Show today's time report
  note track today~N               Show time report from N days ago
  note track week                  Show current week's time report
  note track week~N                Show time report from N weeks ago
  note track month                 Show current month's time report
  note track month~N               Show time report from N months ago
  note track export csv            Export all time data to CSV
  note track export csv today      Export today's time data
  note track export csv week~2     Export time data from 2 weeks ago

In-Note Commands:
  $track activity                  Track activity when note is created
  $track meeting, coding           Track multiple activities

Examples:
  note track "meeting"             # Track meeting activity now
  note track today                 # See today's time tracking
  note track export csv week       # Export this week's time data

Time Tracking Window: 08:00 - 00:00 (configurable)"""
        
        plugin_manager.register_plugin_help("Time Tracking", help_text)