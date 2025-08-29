"""Constants for review mode commands and messages"""


class ReviewCommands:
    """Command aliases for review REPL"""
    
    # Keep/Next commands (advance without changes)
    KEEP = ["keep", "k", "next", "n"]
    
    # Help commands
    HELP = ["help", "h", "?"]
    
    # Quit commands
    QUIT = ["quit", "q", "exit"]
    
    # Status/Progress commands  
    STATUS = ["status", "progress", "p"]
    
    # Back/Previous commands
    BACK = ["back", "prev", "previous", "b"]
    
    # Save commands (save without exit)
    SAVE = ["save", "s"]
    
    # Remove/Delete commands
    REMOVE = ["remove", "rm", "delete", "del"]
    
    # Command prefixes
    EDIT_PREFIX = "edit "
    TODO_PREFIX = "todo "


class ReviewMessages:
    """Success and error messages for review operations"""
    
    # Success messages
    LINE_UPDATED = "✓ Line updated"
    LINE_REMOVED = "✓ Line removed"
    TODO_CREATED = "✓ Todo created: \"{}\""
    BACK_TO_PREVIOUS = "← Back to previous line"
    CHANGES_SAVED = "💾 Changes saved successfully!"
    REVIEW_COMPLETE = "🎉 Review complete!"
    
    # Error messages
    NO_ACTIVE_SESSION = "No active review session"
    EMPTY_EDIT_CONTENT = "Edit content cannot be empty"
    EMPTY_TODO_CONTENT = "Todo content cannot be empty"
    ALREADY_AT_FIRST_LINE = "Already at the first line"
    UNKNOWN_COMMAND = "Unknown command: {}"
    FAILED_TODO_CREATION = "Failed to create todo: {}"
    
    # Command validation messages
    EDIT_REQUIRES_QUOTES = "Edit command must be quoted: edit \"new text\""
    EDIT_REQUIRES_ARGUMENT = "Edit command requires quoted argument: edit \"content\""
    TODO_REQUIRES_QUOTES = "Todo command must be quoted: todo \"task description\""
    TODO_REQUIRES_ARGUMENT = "Todo command requires quoted argument: todo \"content\""
    
    # Progress messages
    SAVING_CHANGES = "Saving changes..."
    REVIEW_INTERRUPTED = "Review interrupted."
    RESUMING_REVIEW = "Resuming review..."
    
    # Quit dialog messages
    UNSAVED_CHANGES_HEADER = "You have unsaved changes:"
    MODIFICATIONS_COUNT = "- {} modifications"
    TODOS_COUNT = "- {} todos created"
    QUIT_OPTIONS = """Options:
  s) Save changes and exit
  c) Cancel changes and exit
  r) Resume review"""
    CHOOSE_OPTION = "Choice [s/c/r]: "
    INVALID_CHOICE = "Please choose 's', 'c', or 'r'"


class ReviewHelpText:
    """Help text for review commands"""
    
    FULL_HELP = """Review Commands:
  keep, k, next, n, [enter]  Keep line unchanged and go to next (default)
  edit "new content"         Replace line with new content
  remove, rm, delete         Remove this line
  todo "task"                Create todo, keep line unchanged
  
Navigation Commands:
  back, prev, b              Go back to previous line
  
Control Commands:
  help, h, ?                 Show this help
  status, progress           Show current progress
  save, s                    Save changes without exiting
  quit, q, exit              Save changes and exit review
  
Notes:
  - Edit and todo commands must use quotes
  - Empty lines can be removed or edited like any other line
  - Use Ctrl+C to interrupt and get save/cancel options"""