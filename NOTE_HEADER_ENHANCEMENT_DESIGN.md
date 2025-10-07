# Note Header Enhancement Design

**Features:** Empty line removal + Enhanced header extraction + Content exclusion

Based on requirements from `todo.md` to improve note structure and display.

## Current vs Proposed Behavior

### **Current Implementation (Already Working)**
The Note Manager already has a solid header system:

✅ **Header Extraction**: Multi-line notes extract first line as header  
✅ **Header Storage**: Persisted in JSON with `"header"` field  
✅ **Review Display**: Headers shown in review mode for multi-line notes  
✅ **Comprehensive Tests**: 8 header extraction tests + 2 review display tests  

### **Current Issues with Todo Requirements**

**Issue 1: Empty Lines Not Removed**
```python
# Current: Empty lines preserved
note "1 on 1\n\ndiscuss with Roberto progress\nproblem with Mike\n\n"

# Creates content: "1 on 1\n\ndiscuss with Roberto progress\nproblem with Mike\n\n"
# Header: "1 on 1" 
# Content still includes empty lines and header line
```

**Issue 2: Header Still Included in Content**
```json
{
    "header": "1 on 1",
    "content": "1 on 1\ndiscuss with Roberto progress\nproblem with Mike"
    // ^^^ Header duplicated in content
}
```

**Issue 3: Review Mode Content**
```
** Line 1 of 3 (Note 1 of 1 (Header: '1 on 1'), from 09:21)
1 on 1                    ← Header line still appears as content
Action> 
```

## Proposed Solution Design

### **Feature 1: Empty Line Removal**

**Implementation Location**: `Note.__init__()` method

```python
def _remove_empty_lines(self, content: str) -> str:
    """Remove empty lines from content"""
    lines = content.split('\n')
    non_empty_lines = [line for line in lines if line.strip()]
    return '\n'.join(non_empty_lines)
```

**Logic**:
- Split content by newlines
- Filter out lines that are empty or whitespace-only
- Rejoin with newlines

**Edge Cases**:
- Empty content → remains empty
- Only empty lines → becomes empty string
- Mixed content → preserves only non-empty lines

### **Feature 2: Enhanced Header Extraction with Content Exclusion**

**Current Logic** (`note.py:21-31`):
```python
def _extract_header(self) -> str:
    lines = self.content.split('\n')
    if len(lines) <= 1:
        return ""  # No header for single-line notes
    first_line = lines[0].strip()
    if not first_line:
        return ""  # No header if first line is empty/whitespace
    return first_line
```

**Enhanced Logic**:
```python
def _process_content_and_header(self, content: str) -> tuple[str, str]:
    """Process content: remove empty lines, extract header, exclude header from content"""
    
    # Step 1: Remove empty lines
    cleaned_content = self._remove_empty_lines(content)
    
    if not cleaned_content:
        return "", ""  # Empty content, no header
    
    lines = cleaned_content.split('\n')
    
    if len(lines) <= 1:
        return cleaned_content, ""  # Single line, no header
    
    # Step 2: Extract header (first line)
    header = lines[0].strip()
    
    # Step 3: Content excludes header line
    content_without_header = '\n'.join(lines[1:])
    
    return content_without_header, header
```

### **Feature 3: Review Mode Display Enhancement**

**Current Display** (`review_repl.py:114-117`):
```python
if current_note.header:
    note_info += f" (Header: '{current_note.header}')"
```

**Enhanced Display**:
```python
def display_note_header(self, note: Note) -> None:
    """Display note header before first line if present"""
    if note.header:
        print(f"\n{note.header}")  # Display header prominently
        print("-" * len(note.header))  # Optional underline

def format_line_info(self, session: ReviewSession) -> str:
    """Format line information with header context"""
    current_note = session.current_note
    note_info = f"Note {session.current_note_index + 1} of {len(session.notes)}"
    
    if current_note.header:
        note_info += f" (Header: '{current_note.header}')"
    
    return f"** Line {session.current_line_index + 1} of {len(lines)} ({note_info}, from {time_str})"
```

## Implementation Plan

### **Phase 1: Core Logic Updates**

#### **Step 1: Modify Note Model**

```python
# note_manager/models/note.py
def __init__(self, id: int, timestamp: str, content: str, **kwargs):
    self.id = id
    self.timestamp = timestamp
    
    # Process content and extract header
    if kwargs.get('header') is not None:
        # Explicit header provided
        self.content = self._remove_empty_lines(content)
        self.header = kwargs['header']
    else:
        # Auto-extract header and process content
        self.content, self.header = self._process_content_and_header(content)
    
    # ... rest of initialization

def _remove_empty_lines(self, content: str) -> str:
    """Remove empty lines from content"""
    if not content:
        return ""
    lines = content.split('\n')
    non_empty_lines = [line for line in lines if line.strip()]
    return '\n'.join(non_empty_lines)

def _process_content_and_header(self, content: str) -> tuple[str, str]:
    """Process content: remove empty lines, extract header, exclude header from content"""
    cleaned_content = self._remove_empty_lines(content)
    
    if not cleaned_content:
        return "", ""
    
    lines = cleaned_content.split('\n')
    
    if len(lines) <= 1:
        return cleaned_content, ""  # Single line, no header
    
    header = lines[0].strip()
    content_without_header = '\n'.join(lines[1:])
    
    return content_without_header, header
```

#### **Step 2: Update Review Display**

```python
# note_manager/cli/review_repl.py
def display_current_line(self, session: ReviewSession) -> None:
    """Display current line with context"""
    current_note = session.current_note
    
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
    
    # ... rest of display logic
```

### **Phase 2: Update Tests**

#### **Step 1: Update Existing Tests**

Many existing tests will need updates since content will change:

```python
# Current test expectation:
content = 'Header Line\nContent line 1\nContent line 2'
note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
assert note.header == 'Header Line'
assert note.content == 'Header Line\nContent line 1\nContent line 2'  # OLD

# New test expectation:
assert note.header == 'Header Line'
assert note.content == 'Content line 1\nContent line 2'  # NEW - header excluded
```

#### **Step 2: Add New Tests**

```python
class TestEmptyLineRemoval(unittest.TestCase):
    def test_remove_empty_lines_basic(self):
        content = "Line 1\n\nLine 2\n\n\nLine 3\n"
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
        expected = "Line 1\nLine 2\nLine 3"
        self.assertEqual(note.content, expected)
    
    def test_remove_empty_lines_with_header(self):
        content = "Header\n\nLine 1\n\nLine 2\n"
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "Header")
        self.assertEqual(note.content, "Line 1\nLine 2")

class TestHeaderContentExclusion(unittest.TestCase):
    def test_header_excluded_from_content(self):
        content = "Meeting Notes\nDiscuss project\nReview timeline"
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "Meeting Notes")
        self.assertEqual(note.content, "Discuss project\nReview timeline")
        
    def test_single_line_no_change(self):
        content = "Single line note"
        note = Note(id=1, timestamp='2025-01-01T10:00:00Z', content=content)
        self.assertEqual(note.header, "")
        self.assertEqual(note.content, "Single line note")
```

### **Phase 3: Integration Testing**

#### **End-to-End Workflow Test**
```python
def test_todo_example_workflow(self):
    """Test the exact example from todo.md"""
    input_content = "1 on 1\ndiscuss with Roberto progress\nproblem with Mike\n\n"
    
    note = Note(id=1, timestamp="2025-09-22T09:25:05.124720", content=input_content)
    
    # Verify structure matches todo.md example
    expected_dict = {
        "id": 1,
        "timestamp": "2025-09-22T09:25:05.124720",
        "content": "discuss with Roberto progress\nproblem with Mike",
        "type": "note",
        "meeting_id": None,
        "context": {},
        "tags": [],
        "todo_id": None,
        "header": "1 on 1"
    }
    
    self.assertEqual(note.to_dict(), expected_dict)
```

## Expected Results

### **Input Example (from todo.md)**
```bash
note "1 on 1
discuss with Roberto progress
problem with Mike

"
```

### **Output JSON**
```json
{
    "id": 1,
    "timestamp": "2025-09-22T09:25:05.124720",
    "content": "discuss with Roberto progress\nproblem with Mike",
    "type": "note",
    "meeting_id": null,
    "context": {},
    "tags": [],
    "todo_id": null,
    "header": "1 on 1"
}
```

### **Review Mode Display**
```
1 on 1
------
** Line 1 of 2 (Note 1 of 1 (Header: '1 on 1'), from 09:21)
discuss with Roberto progress
Action>
```

## Implementation Considerations

### **Backward Compatibility**
- Existing notes in JSON will load correctly (header field already exists)
- Notes without headers continue to work as before
- Explicit header parameter still supported for edge cases

### **Performance Impact**
- Minimal: String processing is fast
- Empty line removal: O(n) where n = number of lines
- No additional I/O operations

### **Edge Cases Handled**
1. Empty content → empty content, no header
2. Only empty lines → empty content, no header  
3. Single line after cleanup → no header extraction
4. Whitespace-only first line → no header
5. Explicit header override → preserved

### **Migration Strategy**
1. Deploy new code (backward compatible)
2. Existing notes continue to work
3. New notes get enhanced processing
4. Gradual migration as notes are edited

## Files to Modify

1. **`note_manager/models/note.py`** - Core logic changes
2. **`note_manager/cli/review_repl.py`** - Display enhancement
3. **`test_new_features.py`** - Update existing tests
4. **Add new test file** - `test_header_enhancements.py`

## Risk Assessment

**Low Risk Implementation**:
- Changes are additive and backward compatible
- Extensive existing test coverage for header functionality  
- Clear behavior specification from todo.md
- No breaking changes to API or storage format

The enhancement builds on the solid existing foundation and provides the exact behavior specified in the requirements.