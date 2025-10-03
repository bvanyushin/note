import csv
from datetime import datetime, date, timedelta
from io import StringIO
from typing import Dict, List, Optional

from ..services.time_tracking_service import TimeTrackingService
from ..models.time_entry import TimeEntry


class TimeTrackingCLI:
    """CLI interface for time tracking commands"""
    
    def __init__(self, time_service: TimeTrackingService):
        """Initialize with time tracking service"""
        self.time_service = time_service
    
    def handle_track_command(self, args: List[str]) -> str:
        """Handle 'note track' command with various subcommands"""
        if not args:
            return self._show_help()
        
        first_arg = args[0]
        
        # Check if first arg is quoted (tracking mode)
        if first_arg.startswith('"') and first_arg.endswith('"'):
            # Tracking mode: note track "activity1, activity2"
            activities_str = first_arg[1:-1]  # Remove quotes
            return self._track_activities(activities_str)
        
        # Check if it's a recognized command (reporting/export mode)
        command = first_arg.lower()

        if command == "export":
            return self._handle_export_command(args[1:])
        elif command in ["today", "week", "month"] or command.startswith(("today~", "week~", "month~")):
            # Extract base command and handle offset if present
            if '~' in command:
                parts = command.split('~')
                base_command = parts[0]
                offset_arg = f"~{parts[1]}"
                return self._handle_report_command(base_command, [offset_arg])
            else:
                return self._handle_report_command(command, args[1:])
        else:
            # If it's not a recognized command, treat it as activity tracking
            # This handles cases where shell removes quotes or user doesn't quote
            activities_str = first_arg
            return self._track_activities(activities_str)
    
    def _track_activities(self, activities_str: str) -> str:
        """Track activities from command line"""
        activities = [a.strip() for a in activities_str.split(',') if a.strip()]
        
        if not activities:
            return "Error: No activities specified"
        
        try:
            entries = self.time_service.track_activities(
                activities=activities,
                end_time=datetime.now(),
                note_id=0  # CLI tracking has no associated note
            )
            
            if not entries:
                return "No time entries created (outside tracking window)"
            
            # Format success message
            total_minutes = sum(entry.duration_minutes for entry in entries)
            activity_summary = ', '.join([f"{entry.activity} ({entry.duration_minutes}min)" for entry in entries])
            
            return f"Tracked {total_minutes}min: {activity_summary}"
            
        except Exception as e:
            return f"Error tracking activities: {str(e)}"
    
    def _handle_report_command(self, period: str, args: List[str]) -> str:
        """Handle report commands (today, week, month)"""
        # Parse time modifier (e.g., today~1, week~2)
        offset = 0
        if args and args[0].startswith('~'):
            try:
                offset = int(args[0][1:])
            except ValueError:
                return f"Invalid offset: {args[0]}"
        
        target_date = self._calculate_target_date(period, offset)
        
        if period == "today":
            return self._generate_daily_report(target_date)
        elif period == "week":
            return self._generate_weekly_report(target_date)
        elif period == "month":
            return self._generate_monthly_report(target_date)
        
        return f"Unknown period: {period}"
    
    def _handle_export_command(self, args: List[str]) -> str:
        """Handle export commands"""
        if not args or args[0].lower() != "csv":
            return "Error: Only CSV export is supported. Use: note track export csv [period]"
        
        # Determine export period
        if len(args) == 1:
            # Export all history
            return self._export_all_csv()
        
        period = args[1].lower()
        if period in ["today", "week", "month"]:
            offset = 0
            if len(args) > 2 and args[2].startswith('~'):
                try:
                    offset = int(args[2][1:])
                except ValueError:
                    return f"Invalid offset: {args[2]}"
            
            target_date = self._calculate_target_date(period, offset)
            return self._export_period_csv(period, target_date)
        
        return f"Unknown export period: {period}"
    
    def _calculate_target_date(self, period: str, offset: int) -> date:
        """Calculate target date based on period and offset"""
        today = date.today()
        
        if period == "today":
            return today - timedelta(days=offset)
        elif period == "week":
            # Find start of current week (Monday)
            days_since_monday = today.weekday()
            week_start = today - timedelta(days=days_since_monday)
            return week_start - timedelta(weeks=offset)
        elif period == "month":
            # First day of current month
            month_start = today.replace(day=1)
            # Subtract months
            for _ in range(offset):
                if month_start.month == 1:
                    month_start = month_start.replace(year=month_start.year - 1, month=12)
                else:
                    month_start = month_start.replace(month=month_start.month - 1)
            return month_start
        
        return today
    
    def _generate_daily_report(self, target_date: date) -> str:
        """Generate daily activity report"""
        totals = self.time_service.get_daily_report(target_date)
        
        if not totals:
            return f"No activities recorded for {target_date.strftime('%A %Y-%m-%d')}"
        
        day_name = target_date.strftime('%A')
        lines = [f"{day_name} ({target_date}):"]

        total_minutes = 0
        # Sort by duration (descending)
        for activity, minutes in sorted(totals.items(), key=lambda x: x[1], reverse=True):
            hours = minutes / 60
            lines.append(f"  {activity:<20} {hours:.1f}h")
            total_minutes += minutes
        
        total_hours = total_minutes / 60
        lines.append(f"  {'Total:':<20} {total_hours:.1f}h")
        
        return '\n'.join(lines)
    
    def _generate_weekly_report(self, week_start: date) -> str:
        """Generate weekly activity report"""
        week_end = week_start + timedelta(days=6)
        totals = self.time_service.get_weekly_report(week_start)
        
        if not totals:
            return f"No activities recorded for week of {week_start.strftime('%b %d')}-{week_end.strftime('%d, %Y')}"
        
        lines = [f"Week of {week_start.strftime('%b %d')}-{week_end.strftime('%d, %Y')}:"]

        total_minutes = 0
        # Sort by duration (descending)
        for activity, minutes in sorted(totals.items(), key=lambda x: x[1], reverse=True):
            hours = minutes / 60
            lines.append(f"  {activity:<20} {hours:.1f}h")
            total_minutes += minutes
        
        total_hours = total_minutes / 60
        lines.append(f"  {'Total:':<20} {total_hours:.1f}h")
        
        return '\n'.join(lines)
    
    def _generate_monthly_report(self, month_start: date) -> str:
        """Generate monthly activity report"""
        # Calculate month end
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1) - timedelta(days=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1) - timedelta(days=1)
        
        # Get entries for the month
        entries = self.time_service.storage.get_entries_for_date_range(month_start, month_end)
        
        if not entries:
            return f"No activities recorded for {month_start.strftime('%B %Y')}"
        
        # Calculate totals
        totals = {}
        for entry in entries:
            if entry.activity in totals:
                totals[entry.activity] += entry.duration_minutes
            else:
                totals[entry.activity] = entry.duration_minutes
        
        lines = [f"{month_start.strftime('%B %Y')}:"]

        total_minutes = 0
        # Sort by duration (descending)
        for activity, minutes in sorted(totals.items(), key=lambda x: x[1], reverse=True):
            hours = minutes / 60
            lines.append(f"  {activity:<20} {hours:.1f}h")
            total_minutes += minutes
        
        total_hours = total_minutes / 60
        lines.append(f"  {'Total:':<20} {total_hours:.1f}h")
        
        return '\n'.join(lines)
    
    def _export_all_csv(self) -> str:
        """Export all time entries to CSV"""
        # Get all entries (this is inefficient but simple for now)
        today = date.today()
        # Go back far enough to catch most data
        start_date = today - timedelta(days=365 * 2)  # 2 years back
        entries = self.time_service.storage.get_entries_for_date_range(start_date, today)
        
        return self._format_csv_export(entries, "all_history")
    
    def _export_period_csv(self, period: str, target_date: date) -> str:
        """Export specific period to CSV"""
        if period == "today":
            entries = self.time_service.storage.get_entries_for_date(target_date)
            period_name = target_date.strftime('%Y-%m-%d')
        elif period == "week":
            week_end = target_date + timedelta(days=6)
            entries = self.time_service.storage.get_entries_for_date_range(target_date, week_end)
            period_name = f"week_{target_date.strftime('%Y-%m-%d')}"
        elif period == "month":
            # Calculate month end
            if target_date.month == 12:
                month_end = target_date.replace(year=target_date.year + 1, month=1) - timedelta(days=1)
            else:
                month_end = target_date.replace(month=target_date.month + 1) - timedelta(days=1)
            entries = self.time_service.storage.get_entries_for_date_range(target_date, month_end)
            period_name = f"month_{target_date.strftime('%Y-%m')}"
        else:
            return f"Unknown period: {period}"
        
        return self._format_csv_export(entries, period_name)
    
    def _format_csv_export(self, entries: List[TimeEntry], period_name: str) -> str:
        """Format entries as CSV"""
        if not entries:
            return f"No entries found for {period_name}"
        
        output = StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['date', 'activity', 'start_time', 'end_time', 'duration_minutes', 'note_id'])
        
        # Write entries
        for entry in sorted(entries, key=lambda x: x.start_time):
            writer.writerow([
                entry.date,
                entry.activity,
                entry.start_time.strftime('%H:%M'),
                entry.end_time.strftime('%H:%M'),
                entry.duration_minutes,
                entry.note_id
            ])
        
        csv_content = output.getvalue()
        output.close()
        
        return f"CSV export for {period_name}:\n\n{csv_content}"
    
    def _show_help(self) -> str:
        """Show help message for time tracking commands"""
        return """Time Tracking Commands:

Tracking:
  note track "activity"              Track single activity
  note track "meeting, coding"       Track multiple activities

Reporting:
  note track today                   Today's report
  note track today~1                 Yesterday's report
  note track week                    This week's report
  note track week~2                  2 weeks ago
  note track month                   This month's report
  note track month~1                 Last month

Export:
  note track export csv              Export all history to CSV
  note track export csv today        Export today to CSV
  note track export csv week~1       Export last week to CSV
  note track export csv month        Export this month to CSV
"""