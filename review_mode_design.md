# Review Mode - Solution Design Document

## Feature Overview
Interactive line-by-line note editing mode with REPL interface, allowing users to keep, edit, remove lines, or create todos from note content.

## Requirements Summary

### Core Functionality
- **Line-by-line review**: Process notes one line at a time
- **Four actions**: `keep` (default), `edit "text"`, `remove`, `todo "text"`
- **REPL interface**: Interactive command prompt for each line
- **Multi-line support**: Handle notes with multiple lines properly
- **Quote validation**: Commands must be quoted, error if not

### Usage Examples
```bash
note review today~1        # Review yesterday's notes
note review week~2         # Review notes from 2 weeks ago
note review today          # Review today's notes
```

### REPL Flow
```
** Line 1 of 3 (Note from 14:30) **
The weather is good
Action> keep

** Line 2 of 3 (Note from 14:30) **
Sun is shoning
Action> edit "Sun is shining"
✓ Line updated

** Line 3 of 3 (Note from 14:30) **
Clouds are invisible
Action> remove
✓ Line removed

** Line 1 of 2 (Note from 16:20) **
I should go for a walk
Action> todo "Go for a walk with the dog"
✓ Todo created: "Go for a walk with the dog"

Review complete! Modified 1 note, created 1 todo.
```

## Architecture Design

### New Components (8 files)

#### 1. Review Engine (`core/review_engine.py`)
```python
class ReviewEngine:
    """Core review session management and business logic"""
    
    def __init__(self, note_manager: NoteManager, todo_provider: TodoProvider, line_processor: LineProcessor)
    def start_review(self, notes: List[Note]) -> ReviewSession
    def process_line_command(self, command: ReviewCommand) -> ReviewResult
    def commit_changes(self) -> CommitResult
    def cancel_review(self) -> None

class ReviewSession:
    """Stateful review session data"""
    notes: List[Note]
    current_note_index: int
    current_line_index: int
    modifications: List[LineModification]
    created_todos: List[TodoCreation]
    total_lines: int
    processed_lines: int

class LineModification:
    note_id: int
    line_index: int
    action: ReviewAction  # KEEP, EDIT, REMOVE
    new_content: Optional[str]
    original_content: str

class TodoCreation:
    content: str
    source_note_id: int
    source_line_index: int
    context: Dict[str, Any]

class ReviewResult:
    success: bool
    error: Optional[str]
    continue_session: bool

class CommitResult:
    modified_notes: int
    removed_lines: int
    created_todos: int
    errors: List[str]
```

#### 2. REPL Interface (`cli/review_repl.py`)
```python
class ReviewREPL:
    """Interactive review command processor"""
    
    def __init__(self, review_engine: ReviewEngine, output_formatter: OutputFormatter, command_parser: ReviewCommandParser)
    def run_review_session(self, notes: List[Note]) -> CommitResult
    def display_line_context(self, session: ReviewSession, line: str) -> None
    def handle_command_result(self, result: ReviewResult) -> None
    def confirm_cancel(self) -> bool
    def show_progress(self, session: ReviewSession) -> None

class REPLState:
    """REPL session state"""
    running: bool
    interrupted: bool
    show_help: bool
```

#### 3. Command Parser (`cli/review_command_parser.py`)
```python
class ReviewCommandParser:
    """Parse and validate review REPL commands"""
    
    def parse(self, user_input: str) -> ReviewCommand
    def parse_edit_command(self, args: str) -> ReviewCommand
    def parse_todo_command(self, args: str) -> ReviewCommand
    def validate_quoted_argument(self, args: str, command_name: str) -> Tuple[bool, str]

# Command classes
class ReviewCommand(ABC):
    pass

class KeepCommand(ReviewCommand):
    pass

class EditCommand(ReviewCommand):
    new_content: str

class RemoveCommand(ReviewCommand):
    pass

class TodoCommand(ReviewCommand):
    todo_content: str

class InvalidCommand(ReviewCommand):
    error_message: str

class HelpCommand(ReviewCommand):
    pass

class QuitCommand(ReviewCommand):
    pass
```

#### 4. Line Processor (`core/line_processor.py`)
```python
class LineProcessor:
    """Handle note content modification operations"""
    
    def split_note_into_lines(self, note: Note) -> List[str]
    def apply_modifications(self, note: Note, modifications: List[LineModification]) -> Note
    def validate_line_modifications(self, modifications: List[LineModification]) -> List[str]
    def preserve_note_metadata(self, original: Note, new_content: str) -> Note

class LineInfo:
    """Information about a line in context"""
    content: str
    line_number: int
    note_id: int
    note_timestamp: str
    is_empty: bool
```

#### 5. Todo Provider System (`todo/base.py`)
```python
class TodoProvider(ABC):
    """Abstract todo manager interface"""
    
    @abstractmethod
    def create_todo(self, content: str, context: Dict[str, Any]) -> TodoResult
    
    @abstractmethod
    def is_configured(self) -> bool
    
    @abstractmethod
    def get_provider_name(self) -> str

class TodoResult:
    success: bool
    todo_id: Optional[str]
    provider_name: str
    error: Optional[str]
    
class TodoContext:
    """Context information for todo creation"""
    source_note_id: int
    source_line_content: str
    source_timestamp: str
    review_session_id: str
```

#### 6. Todo Provider Implementation (`todo/empty_todo_provider.py`)
```python
class EmptyTodoProvider(TodoProvider):
    """Placeholder implementation for development"""
    
    def create_todo(self, content: str, context: Dict[str, Any]) -> TodoResult:
        """Just print todo for now - placeholder for future integrations"""
        print(f"📋 TODO: {content}")
        return TodoResult(
            success=True,
            todo_id=None,
            provider_name="empty",
            error=None
        )
    
    def is_configured(self) -> bool:
        return True
    
    def get_provider_name(self) -> str:
        return "Empty Todo Provider (Development)"
```

#### 7. Review Command (`commands/review_command.py`)
```python
class ReviewNotesCommand(Command):
    """Review notes command integration"""
    
    def __init__(self, note_manager: NoteManager, review_engine: ReviewEngine, 
                 cli_helper: NoteCLIHelper, output_formatter: OutputFormatter)
    
    def execute(self, time_arg: str = "today", **kwargs) -> None:
        """Execute review command with time parsing"""
        
        # Parse time argument (reuse existing CLI logic)
        base, offset = self.cli_helper.parse_time_modifier(time_arg)
        
        # Get notes for specified time period
        if base == "today":
            notes = self.get_notes_for_day(offset)
        elif base == "week":
            notes = self.get_notes_for_week(offset)
        else:
            raise ValueError(f"Invalid time argument: {time_arg}")
        
        if not notes:
            print(f"No notes found for {self.format_time_description(base, offset)}")
            return
        
        # Display review summary
        total_lines = sum(len(note.content.split('\n')) for note in notes)
        print(f"Starting review of {len(notes)} notes ({total_lines} lines)")
        print("Commands: keep, edit \"text\", remove, todo \"text\", help, quit")
        print()
        
        # Start REPL review session
        repl = ReviewREPL(self.review_engine, self.output_formatter, ReviewCommandParser())
        commit_result = repl.run_review_session(notes)
        
        # Display results
        self.display_review_summary(commit_result)
    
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
    
    def display_review_summary(self, result: CommitResult) -> None:
        """Display review completion summary"""
        print(f"\n✅ Review complete!")
        print(f"   Modified notes: {result.modified_notes}")
        print(f"   Removed lines: {result.removed_lines}")
        print(f"   Created todos: {result.created_todos}")
        
        if result.errors:
            print(f"\n⚠️  {len(result.errors)} errors occurred:")
            for error in result.errors:
                print(f"   - {error}")
```

#### 8. Todo Factory (`todo/todo_factory.py`)
```python
class TodoFactory:
    """Factory for creating todo providers"""
    
    @staticmethod
    def create_provider(config: Dict[str, Any]) -> TodoProvider:
        """Create todo provider based on configuration"""
        provider_type = config.get("todo", {}).get("provider", "empty")
        
        if provider_type == "empty":
            return EmptyTodoProvider()
        elif provider_type == "todoist":
            return TodoistProvider(config["todo"]["todoist"])
        elif provider_type == "things":
            return ThingsProvider(config["todo"]["things"])
        else:
            raise ValueError(f"Unknown todo provider: {provider_type}")
```

### Integration with Existing Architecture

#### DI Container Updates (`di/service_configurator.py`)
```python
class ServiceConfigurator:
    @staticmethod
    def create_configured_container() -> DIContainer:
        container = DIContainer()
        
        # ... existing registrations ...
        
        # Todo provider (factory registration)
        container.register_factory(TodoProvider, lambda c: TodoFactory.create_provider(
            c.get(AppConfigManager).load_config()
        ))
        
        # Review components (singletons)
        container.register_singleton(LineProcessor)
        container.register_singleton(ReviewEngine, lambda c: ReviewEngine(
            c.get(NoteManager), 
            c.get(TodoProvider),
            c.get(LineProcessor)
        ))
        
        # REPL components (transient - new instance per review)
        container.register_transient(ReviewCommandParser)
        container.register_transient(ReviewREPL, lambda c: ReviewREPL(
            c.get(ReviewEngine),
            c.get(OutputFormatter), 
            c.get(ReviewCommandParser)
        ))
        
        return container

# Command registration update
def register_review_commands(registry: CommandRegistry, container: DIContainer):
    registry.register("review", lambda: ReviewNotesCommand(
        container.get(NoteManager),
        container.get(ReviewEngine),
        container.get(NoteCLIHelper),
        container.get(OutputFormatter)
    ))
```

#### Configuration Schema Updates
```json
{
  "storage": {
    "type": "json",
    "file_path": "~/Documents/my-notes.json"
  },
  "sync_providers": {
    "telegram": {
      "enabled": true,
      "bot_token": "your_token",
      "allowed_user_id": 123456789,
      "sync_interval_minutes": 10,
      "sync_staleness_multiplier": 1.5
    }
  },
  "todo": {
    "provider": "empty",
    "todoist": {
      "api_token": "",
      "default_project": ""
    },
    "things": {
      "url_scheme": "things:///"
    }
  },
  "review": {
    "show_progress": true,
    "confirm_destructive_actions": true,
    "auto_save_session": false
  }
}
```

## Detailed Behavioral Specifications

### REPL Commands

#### 1. Keep Command (Default)
```
Input: "" | "keep" | "k"
Action: Leave line unchanged, move to next
Output: Silent (no confirmation message)
```

#### 2. Edit Command
```
Input: edit "new content"
Validation: Must be quoted
Action: Replace line content with new text
Output: "✓ Line updated"
Error: "❌ Edit command must be quoted: edit \"new text\""
```

#### 3. Remove Command
```
Input: "remove" | "rm" | "delete"
Action: Mark line for removal
Output: "✓ Line removed"
Special: If removing creates empty note, prompt for confirmation
```

#### 4. Todo Command
```
Input: todo "task description"
Validation: Must be quoted
Action: Create todo via provider, keep original line
Output: "✓ Todo created: \"task description\""
Error: "❌ Todo command must be quoted: todo \"task description\""
```

#### 5. Control Commands
```
Input: "help" | "h" | "?"
Action: Show command help

Input: "quit" | "q" | Ctrl+C
Action: Prompt for save/cancel/continue

Input: "status" | "progress"
Action: Show current progress (line X of Y, note A of B)
```

### Error Handling

#### Command Parsing Errors
```python
# Invalid command
Action> invalid_command
❌ Unknown command: invalid_command
Type 'help' for available commands

# Missing quotes
Action> edit new content
❌ Edit command must be quoted: edit "new text"

# Empty quotes
Action> edit ""
❌ Edit content cannot be empty
```

#### System Errors
```python
# Todo provider failure
Action> todo "task"
❌ Failed to create todo: API connection error

# Storage failure during commit
❌ Failed to save changes: Permission denied on notes file
```

### Session Management

#### Progress Tracking
```
** Line 3 of 15 (Note 2 of 4, from 14:30) **
Current line content here
Action> status
Progress: Line 3 of 15 total (20%), Note 2 of 4
```

#### Interruption Handling
```
Action> ^C
Review interrupted. You have unsaved changes:
- Modified 2 lines
- Removed 1 line  
- Created 1 todo

Options:
  s) Save changes and exit
  c) Cancel changes and exit  
  r) Resume review
Choice [s/c/r]: 
```

### Multi-line Note Handling

#### Line Numbering
```
** Line 1 of 3 (Note from 14:30) **
First line of multi-line note
Action> keep

** Line 2 of 3 (Note from 14:30) **  
Second line of same note
Action> edit "Modified second line"

** Line 3 of 3 (Note from 14:30) **
Third line of same note  
Action> remove
```

#### Empty Line Handling
```
** Line 2 of 4 (Note from 14:30) **
[Empty line]
Action> remove
✓ Empty line removed
```

## Testing Strategy

### Unit Tests (High Priority)
1. **ReviewEngine**
   - Session creation and management
   - Line modification tracking
   - Commit/cancel operations

2. **ReviewCommandParser**
   - Command parsing edge cases
   - Quote validation
   - Error message formatting

3. **LineProcessor**
   - Line splitting and joining
   - Modification application order
   - Metadata preservation

### Integration Tests (Medium Priority)
4. **REPL Flow**
   - Complete review sessions
   - Interruption and resume
   - Multi-note processing

5. **Todo Integration**  
   - Todo provider interaction
   - Error handling from providers
   - Context information passing

### End-to-End Tests (Lower Priority)
6. **Full Command Flow**
   - `note review today~1` complete flow
   - File system changes
   - Configuration integration

## Future Enhancement Opportunities

### Phase 2 Features
1. **Session Persistence**: Save/resume interrupted reviews
2. **Batch Operations**: `edit-all "pattern" "replacement"`
3. **Preview Mode**: Show all changes before committing
4. **Undo Support**: Revert individual modifications

### Phase 3 Features
1. **Advanced Todo Providers**: Todoist, Things, Notion integration
2. **Review Templates**: Predefined review workflows
3. **Export Reviews**: Generate change logs, review reports
4. **Collaborative Reviews**: Share review sessions

### Phase 4 Features  
1. **AI-Assisted Reviews**: Suggest edits, auto-categorize
2. **Voice Commands**: Voice-to-text editing
3. **Mobile Interface**: Web-based review interface
4. **Analytics**: Review patterns, productivity metrics

## Architecture Benefits

✅ **Maintains SOLID Principles**: Each component has single responsibility  
✅ **Integrates with DI Container**: All dependencies properly injected  
✅ **Follows Existing Patterns**: Uses command pattern, similar to sync providers  
✅ **Extensible**: Easy to add new review commands or todo providers  
✅ **Testable**: Clear interfaces enable comprehensive testing  
✅ **Non-Breaking**: No changes to existing CLI commands  
✅ **Plugin Architecture**: Todo providers follow established pattern  
✅ **Stateful Session Management**: Handles complex multi-step workflows  

## Implementation Priority

1. **Phase 1**: Core review engine, basic REPL, empty todo provider
2. **Phase 2**: Command integration, error handling, progress display  
3. **Phase 3**: Session interruption, multi-line support, comprehensive testing
4. **Phase 4**: Advanced todo providers, enhancement features

This design provides a robust foundation for interactive note editing while maintaining architectural consistency with the existing codebase.