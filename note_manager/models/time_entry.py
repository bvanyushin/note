from dataclasses import dataclass
from datetime import datetime, time
from typing import Dict, Any


@dataclass
class TimeEntry:
    """Represents a single time tracking entry"""
    activity: str
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    note_id: int
    date: str  # YYYY-MM-DD for easy grouping
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'activity': self.activity,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'duration_minutes': self.duration_minutes,
            'note_id': self.note_id,
            'date': self.date
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TimeEntry':
        """Create from dictionary"""
        return cls(
            activity=data['activity'],
            start_time=datetime.fromisoformat(data['start_time']),
            end_time=datetime.fromisoformat(data['end_time']),
            duration_minutes=data['duration_minutes'],
            note_id=data['note_id'],
            date=data['date']
        )


@dataclass
class TimeWindow:
    """Represents the active tracking window (e.g., 08:00-00:00)"""
    start_time: time  # e.g., time(8, 0)
    end_time: time    # e.g., time(0, 0) - midnight
    
    def is_within_window(self, dt: datetime) -> bool:
        """Check if datetime is within tracking window"""
        current_time = dt.time()

        # Handle midnight crossing (e.g., 08:00-00:00)
        if self.end_time == time(0, 0):
            # Valid: 08:00-23:59 and 00:00:XX (midnight minute)
            # Invalid: 00:01-07:59
            return current_time >= self.start_time or (current_time.hour == 0 and current_time.minute == 0)
        else:
            return self.start_time <= current_time <= self.end_time
    
    def clip_to_window(self, dt: datetime) -> datetime:
        """Clip datetime to tracking window boundaries"""
        current_time = dt.time()
        
        # If before start_time, move to start_time
        if current_time < self.start_time and self.end_time != time(0, 0):
            return dt.replace(hour=self.start_time.hour, minute=self.start_time.minute, second=0, microsecond=0)
        
        # If after end_time (midnight), move to midnight
        if self.end_time == time(0, 0) and current_time > self.start_time:
            return dt.replace(hour=0, minute=0, second=0, microsecond=0)
        
        return dt
    
    def get_window_start_for_date(self, dt: datetime) -> datetime:
        """Get the start of tracking window for given date"""
        return dt.replace(
            hour=self.start_time.hour, 
            minute=self.start_time.minute, 
            second=0, 
            microsecond=0
        )