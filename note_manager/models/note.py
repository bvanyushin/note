from datetime import datetime
from typing import List, Dict, Any, Optional


class Note:
    """Note data model"""
    def __init__(self, id: int, timestamp: str, content: str, 
                 note_type: str = "note", meeting_id: Optional[str] = None,
                 context: Optional[Dict] = None, tags: Optional[List[str]] = None,
                 todo_id: Optional[str] = None, header: Optional[str] = None):
        self.id = id
        self.timestamp = timestamp
        self.content = content
        self.type = note_type
        self.meeting_id = meeting_id
        self.context = context or {}
        self.tags = tags or []
        self.todo_id = todo_id
        self.header = header or self._extract_header()
    
    def _extract_header(self) -> str:
        """Extract header from first line of content, only for multi-line notes"""
        if not self.content:
            return ""
        lines = self.content.split('\n')
        if len(lines) <= 1:
            return ""  # No header for single-line notes
        first_line = lines[0].strip()
        if not first_line:
            return ""  # No header if first line is empty/whitespace
        return first_line
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert note to dictionary"""
        return {
            'id': self.id,
            'timestamp': self.timestamp,
            'content': self.content,
            'type': self.type,
            'meeting_id': self.meeting_id,
            'context': self.context,
            'tags': self.tags,
            'todo_id': self.todo_id,
            'header': self.header
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Note':
        """Create note from dictionary"""
        return cls(
            id=data['id'],
            timestamp=data['timestamp'],
            content=data['content'],
            note_type=data.get('type', 'note'),
            meeting_id=data.get('meeting_id'),
            context=data.get('context', {}),
            tags=data.get('tags', []),
            todo_id=data.get('todo_id'),
            header=data.get('header')
        )
    
    def get_datetime(self) -> datetime:
        """Get datetime object from timestamp"""
        return datetime.fromisoformat(self.timestamp)