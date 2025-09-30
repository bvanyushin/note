from abc import ABC, abstractmethod
from datetime import date
from typing import List, Dict, Optional

from ..models.time_entry import TimeEntry


class TimeStorageInterface(ABC):
    """Abstract interface for time tracking storage"""
    
    @abstractmethod
    def add_entries(self, entries: List[TimeEntry]) -> None:
        """Add multiple time entries"""
        pass
    
    @abstractmethod
    def get_entries_for_date(self, target_date: date) -> List[TimeEntry]:
        """Get all entries for a specific date"""
        pass
    
    @abstractmethod
    def get_entries_for_date_range(self, start_date: date, end_date: date) -> List[TimeEntry]:
        """Get all entries within date range (inclusive)"""
        pass
    
    @abstractmethod
    def get_last_entry(self) -> Optional[TimeEntry]:
        """Get the most recent time entry"""
        pass
    
    @abstractmethod
    def get_activity_totals_for_date(self, target_date: date) -> Dict[str, int]:
        """Get total minutes per activity for a specific date"""
        pass
    
    @abstractmethod
    def get_activity_totals_for_week(self, week_start: date) -> Dict[str, int]:
        """Get total minutes per activity for a week starting from week_start"""
        pass