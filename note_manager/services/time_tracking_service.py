from datetime import datetime, date, time, timedelta
from typing import List, Dict, Optional

from ..models.time_entry import TimeEntry, TimeWindow
from ..storage.time_storage_interface import TimeStorageInterface


class TimeTrackingService:
    """Service for managing time tracking operations"""
    
    def __init__(self, storage: TimeStorageInterface, window: TimeWindow):
        """Initialize with storage implementation and time window"""
        self.storage = storage
        self.window = window
    
    def track_activities(self, activities: List[str], end_time: datetime, note_id: int) -> List[TimeEntry]:
        """Track multiple activities ending at the given time"""
        # Get the last entry to determine start time
        last_entry = self.storage.get_last_entry()

        # Calculate start time: use the later of today's window start or last entry end time
        window_start = self.window.get_window_start_for_date(end_time)

        if last_entry is None:
            start_time = window_start
        else:
            # If last entry is from a different day, start from today's window start
            if last_entry.end_time.date() < end_time.date():
                start_time = window_start
            else:
                # Same day: use the later of window start or last entry end
                start_time = max(window_start, last_entry.end_time)

        # Clip times to tracking window
        clipped_start = self._clip_to_tracking_window(start_time)
        clipped_end = self._clip_to_tracking_window(end_time)
        
        # Skip if outside tracking window
        if not self.window.is_within_window(clipped_end):
            return []
        
        # Calculate total duration in minutes
        total_duration = int((clipped_end - clipped_start).total_seconds() / 60)
        
        # Skip if no time elapsed
        if total_duration <= 0:
            return []
        
        # Split duration among activities
        duration_per_activity = total_duration // len(activities)
        remaining_minutes = total_duration % len(activities)
        
        # Create entries
        entries = []
        current_start = clipped_start
        
        for i, activity in enumerate(activities):
            # Add extra minute to first activities if there's remainder
            activity_duration = duration_per_activity
            if i < remaining_minutes:
                activity_duration += 1
            
            activity_end = current_start + timedelta(minutes=activity_duration)
            
            entry = TimeEntry(
                activity=activity.strip(),
                start_time=current_start,
                end_time=activity_end,
                duration_minutes=activity_duration,
                note_id=note_id,
                date=clipped_end.date().isoformat()
            )
            entries.append(entry)
            current_start = activity_end
        
        # Store entries
        self.storage.add_entries(entries)
        return entries
    
    def get_daily_report(self, target_date: date) -> Dict[str, int]:
        """Get activity totals for a specific day"""
        return self.storage.get_activity_totals_for_date(target_date)
    
    def get_weekly_report(self, week_start: date) -> Dict[str, int]:
        """Get activity totals for a week"""
        return self.storage.get_activity_totals_for_week(week_start)
    
    def _clip_to_tracking_window(self, dt: datetime) -> datetime:
        """Clip datetime to tracking window, handling day boundaries"""
        current_time = dt.time()
        
        # For 8:00-00:00 window, times between 00:01-07:59 are outside
        if self.window.end_time == time(0, 0):  # Midnight crossing window
            if current_time > time(0, 0) and current_time < self.window.start_time:
                # Between 00:01 and start_time - move to midnight of previous day
                return dt.replace(hour=0, minute=0, second=0, microsecond=0)
        
        if not self.window.is_within_window(dt):
            # If before window start, move to window start
            if current_time < self.window.start_time:
                return dt.replace(
                    hour=self.window.start_time.hour,
                    minute=self.window.start_time.minute,
                    second=0,
                    microsecond=0
                )
        
        return dt