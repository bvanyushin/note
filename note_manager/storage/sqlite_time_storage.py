import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

from .time_storage_interface import TimeStorageInterface
from ..models.time_entry import TimeEntry
from ..config.path_manager import PathManager


class SqliteTimeStorage(TimeStorageInterface):
    """SQLite implementation of time tracking storage"""
    
    def __init__(self, path_manager: PathManager):
        """Initialize with path manager"""
        self.path_manager = path_manager
        self.db_path = path_manager.get_app_dir() / 'time_tracking.db'
        self._init_database()
    
    def _init_database(self) -> None:
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS time_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    activity TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    duration_minutes INTEGER NOT NULL,
                    note_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for common queries
            conn.execute('CREATE INDEX IF NOT EXISTS idx_date ON time_entries(date)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_activity ON time_entries(activity)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_end_time ON time_entries(end_time)')
            
            conn.commit()
    
    def add_entries(self, entries: List[TimeEntry]) -> None:
        """Add multiple time entries"""
        if not entries:
            return
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            for entry in entries:
                cursor.execute('''
                    INSERT INTO time_entries 
                    (activity, start_time, end_time, duration_minutes, note_id, date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    entry.activity,
                    entry.start_time.isoformat(),
                    entry.end_time.isoformat(),
                    entry.duration_minutes,
                    entry.note_id,
                    entry.date
                ))
            
            conn.commit()
    
    def get_entries_for_date(self, target_date: date) -> List[TimeEntry]:
        """Get all entries for a specific date"""
        date_str = target_date.isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT activity, start_time, end_time, duration_minutes, note_id, date
                FROM time_entries 
                WHERE date = ?
                ORDER BY start_time
            ''', (date_str,))
            
            return [self._row_to_entry(row) for row in cursor.fetchall()]
    
    def get_entries_for_date_range(self, start_date: date, end_date: date) -> List[TimeEntry]:
        """Get all entries within date range (inclusive)"""
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT activity, start_time, end_time, duration_minutes, note_id, date
                FROM time_entries 
                WHERE date BETWEEN ? AND ?
                ORDER BY start_time
            ''', (start_str, end_str))
            
            return [self._row_to_entry(row) for row in cursor.fetchall()]
    
    def get_last_entry(self) -> Optional[TimeEntry]:
        """Get the most recent time entry"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT activity, start_time, end_time, duration_minutes, note_id, date
                FROM time_entries 
                ORDER BY end_time DESC
                LIMIT 1
            ''')
            
            row = cursor.fetchone()
            return self._row_to_entry(row) if row else None
    
    def get_activity_totals_for_date(self, target_date: date) -> Dict[str, int]:
        """Get total minutes per activity for a specific date"""
        date_str = target_date.isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT activity, SUM(duration_minutes) as total_minutes
                FROM time_entries 
                WHERE date = ?
                GROUP BY activity
                ORDER BY activity
            ''', (date_str,))
            
            return {row[0]: row[1] for row in cursor.fetchall()}
    
    def get_activity_totals_for_week(self, week_start: date) -> Dict[str, int]:
        """Get total minutes per activity for a week starting from week_start"""
        week_end = week_start + timedelta(days=6)
        start_str = week_start.isoformat()
        end_str = week_end.isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT activity, SUM(duration_minutes) as total_minutes
                FROM time_entries 
                WHERE date BETWEEN ? AND ?
                GROUP BY activity
                ORDER BY activity
            ''', (start_str, end_str))
            
            return {row[0]: row[1] for row in cursor.fetchall()}
    
    def get_all_activities(self) -> List[str]:
        """Get list of all unique activities"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT activity 
                FROM time_entries 
                ORDER BY activity
            ''')
            
            return [row[0] for row in cursor.fetchall()]
    
    def get_activity_stats(self, activity: str, days: int = 30) -> Dict[str, float]:
        """Get statistics for a specific activity over last N days"""
        cutoff_date = date.today() - timedelta(days=days)
        cutoff_str = cutoff_date.isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    COUNT(*) as session_count,
                    SUM(duration_minutes) as total_minutes,
                    AVG(duration_minutes) as avg_minutes,
                    MIN(duration_minutes) as min_minutes,
                    MAX(duration_minutes) as max_minutes
                FROM time_entries 
                WHERE activity = ? AND date >= ?
            ''', (activity, cutoff_str))
            
            row = cursor.fetchone()
            if row and row[0] > 0:
                return {
                    'session_count': row[0],
                    'total_hours': row[1] / 60,
                    'avg_session_minutes': row[2],
                    'min_session_minutes': row[3],
                    'max_session_minutes': row[4]
                }
            
            return {}
    
    def cleanup_old_entries(self, days_to_keep: int = 365) -> int:
        """Remove entries older than specified days (for maintenance)"""
        cutoff_date = date.today() - timedelta(days=days_to_keep)
        cutoff_str = cutoff_date.isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM time_entries 
                WHERE date < ?
            ''', (cutoff_str,))
            
            deleted_count = cursor.rowcount
            conn.commit()
            
            return deleted_count
    
    def _row_to_entry(self, row) -> TimeEntry:
        """Convert database row to TimeEntry object"""
        activity, start_time_str, end_time_str, duration_minutes, note_id, date_str = row
        
        return TimeEntry(
            activity=activity,
            start_time=datetime.fromisoformat(start_time_str),
            end_time=datetime.fromisoformat(end_time_str),
            duration_minutes=duration_minutes,
            note_id=note_id,
            date=date_str
        )