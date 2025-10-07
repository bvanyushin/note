# Claude Code Architecture Transfer Guide

**Transfer the Note Manager's proven architecture patterns to new projects**

This guide documents how to apply the modular architecture, dependency injection, backup systems, and comprehensive testing approach from the Note Manager project to any new Claude Code project.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Data Separation Strategy](#data-separation-strategy)
3. [Project Structure Setup](#project-structure-setup)
4. [Dependency Injection Implementation](#dependency-injection-implementation)
5. [Configuration Management](#configuration-management)
6. [Backup System Implementation](#backup-system-implementation)
7. [Testing Strategy](#testing-strategy)
8. [Command Pattern Implementation](#command-pattern-implementation)
9. [Integration Patterns](#integration-patterns)
10. [Implementation Checklist](#implementation-checklist)

---

## Architecture Overview

The Note Manager follows clean architecture principles with clear separation of concerns:

```
Entry Points (main.py, daemon.py)
    ↓ (3 lines each - DI container instantiation)
CLI Layer (interfaces)
    ↓ (delegates to command registry)
Command Layer (command classes)
    ↓ (uses business logic)
Core Business Logic (managers, engines)
    ↓ (uses storage & config)
Infrastructure (Storage, Config, DI)
    ↓
Data Layer (files, databases)
```

### Key Principles Applied

1. **Single Responsibility Principle** - Each class has one job
2. **Dependency Injection** - No hard-coded dependencies
3. **Command Pattern** - All user interactions through commands
4. **Factory Pattern** - Service creation abstracted
5. **Transaction Support** - Atomic operations with rollback
6. **Comprehensive Testing** - Unit, integration, and error scenario tests

---

## Data Separation Strategy

**CRITICAL FOUNDATION: Clean separation of application code and user data**

See [DATA_SEPARATION_STRATEGY.md](./DATA_SEPARATION_STRATEGY.md) for the complete guide to implementing clean data separation.

### Quick Summary

The Note Manager keeps application code completely separate from user data:

```
Application Code (Repository)         User Data (Home Directory)
├── /project/your-app/               ├── ~/.your-app-files/
│   ├── your_app/ (code only)        │   ├── your-data.json (user content)
│   ├── tests/ (temp data only)      │   ├── your-config.json (user settings)
│   └── config-examples/ (templates) │   └── backups/ (automatic backups)
└── [In version control]             └── [NEVER in git]
```

### Key Implementation Points

```python
# your_project/config/path_manager.py
class PathManager:
    def __init__(self, app_dir_name: str = ".your-app-files"):
        # CRITICAL: User data goes to home directory
        self.app_dir = Path.home() / app_dir_name
        self.app_dir.mkdir(exist_ok=True)
    
    @property
    def config_file(self) -> Path:
        return self.app_dir / "your-app-config.json"
    
    @property
    def data_file(self) -> Path:
        return self.app_dir / "your-app-data.json"
```

### Benefits You Get

- ✅ **Security**: API tokens never committed to git
- ✅ **Privacy**: User data never leaves their machine accidentally  
- ✅ **Durability**: User data survives app updates/reinstalls
- ✅ **Collaboration**: Multiple developers can work without data conflicts
- ✅ **Portability**: Repository can be public, data stays private

**This pattern is the foundation that makes everything else possible.**

---

## Project Structure Setup

### Step 1: Create Modular Directory Structure

```bash
your_project/
├── your_project_name/              # Main package
│   ├── __init__.py
│   ├── models/                     # Data models
│   │   ├── __init__.py
│   │   └── your_entity.py          # Core entities
│   ├── storage/                    # Data persistence
│   │   ├── __init__.py
│   │   ├── base.py                 # Abstract interfaces
│   │   └── json_storage.py         # Implementation
│   ├── core/                       # Business logic
│   │   ├── __init__.py
│   │   ├── your_manager.py         # Main business logic
│   │   └── your_engine.py          # Complex operations
│   ├── config/                     # Configuration management
│   │   ├── __init__.py
│   │   ├── path_manager.py         # File path management
│   │   ├── app_config_manager.py   # App configuration
│   │   └── state_manager.py        # State tracking
│   ├── cli/                        # Command-line interfaces
│   │   ├── __init__.py
│   │   └── main_cli.py             # Main CLI interface
│   ├── commands/                   # Command pattern
│   │   ├── __init__.py
│   │   ├── base.py                 # Command interfaces
│   │   ├── your_commands.py        # Command implementations
│   │   └── factories.py            # Command registration
│   ├── di/                         # Dependency injection
│   │   ├── __init__.py
│   │   ├── container.py            # DI container
│   │   └── service_configurator.py # Service registration
│   ├── backup/                     # Backup system
│   │   ├── __init__.py
│   │   ├── base.py                 # Backup interfaces
│   │   ├── local_backup.py         # Local file backup
│   │   └── backup_manager.py       # Backup orchestration
│   ├── utils/                      # Utility functions
│   │   ├── __init__.py
│   │   └── your_utils.py           # Helper functions
│   └── main.py                     # Main entry point
├── tests/                          # Test files
│   ├── test_config_management.py
│   ├── test_core_logic.py
│   ├── test_commands.py
│   └── test_integration.py
├── config-examples/                # Example configurations
│   └── app-config.json
└── main.py                         # Entry script
```

### Step 2: Copy Core Infrastructure Files

Copy these foundational files from the Note Manager and adapt them:

```bash
# Essential files to copy and modify:
your_project/di/container.py                    # DI container (minimal changes)
your_project/di/service_configurator.py         # Adapt service registrations
your_project/config/path_manager.py             # Change app directory name
your_project/backup/base.py                     # Copy backup interfaces
your_project/backup/local_backup.py             # Copy local backup implementation
your_project/backup/backup_manager.py           # Copy backup orchestration
your_project/commands/base.py                   # Copy command interfaces
```

---

## Dependency Injection Implementation

### Step 1: Copy DI Container (Minimal Changes Needed)

```python
# your_project/di/container.py
# Copy the entire DIContainer class from Note Manager
# This is generic and works for any project

from typing import Any, Callable, Dict, Type, TypeVar, get_type_hints
import inspect

T = TypeVar('T')

class DIContainer:
    """Simple dependency injection container"""
    # [Copy the entire implementation from note_manager/di/container.py]
```

### Step 2: Create Project-Specific Service Configurator

```python
# your_project/di/service_configurator.py
from .container import DIContainer
from ..config.path_manager import PathManager
from ..config.app_config_manager import AppConfigManager
from ..core.your_manager import YourManager
from ..storage.json_storage import JsonStorageBackend

class ServiceConfigurator:
    """Configure services for your project"""
    
    @staticmethod
    def create_configured_container() -> DIContainer:
        container = DIContainer()
        
        # Infrastructure (Singletons)
        container.register_singleton(PathManager, PathManager)
        container.register_singleton(AppConfigManager, AppConfigManager)
        
        # Storage (Factory based on config)
        container.register_factory(StorageBackend, lambda c: 
            JsonStorageBackend(c.get(AppConfigManager).get_storage_config()["file_path"])
        )
        
        # Business Logic (Singletons)
        container.register_singleton(YourManager, YourManager)
        
        # CLI (Transient)
        container.register_transient(YourCLI, YourCLI)
        
        return container
```

### Step 3: Create Entry Points (3-Line Pattern)

```python
# main.py - Main application entry
#!/usr/bin/env python3
from your_project.di.service_configurator import ServiceConfigurator
from your_project.cli.main_cli import YourCLI

def main():
    container = ServiceConfigurator.create_configured_container()
    cli = container.get(YourCLI)
    cli.run(sys.argv[1:])

if __name__ == '__main__':
    main()
```

---

## Configuration Management

### Step 1: Adapt Path Manager

```python
# your_project/config/path_manager.py
from pathlib import Path

class PathManager:
    """Manages application file paths and directories"""
    
    def __init__(self, app_dir_name: str = ".your-app-files"):  # Change this
        self.app_dir = Path.home() / app_dir_name
        self.app_dir.mkdir(exist_ok=True)
    
    @property
    def config_file(self) -> Path:
        """Path to main configuration file"""
        return self.app_dir / "your-app-config.json"  # Change this
    
    @property
    def default_data_file(self) -> Path:
        """Path to default data storage file"""
        return self.app_dir / "your-app-data.json"  # Change this
    
    # Add other file paths specific to your project
```

### Step 2: Create App-Specific Config Manager

```python
# your_project/config/app_config_manager.py
import json
from typing import Dict, Any
from .path_manager import PathManager

class AppConfigManager:
    """Manages main application configuration"""
    
    def __init__(self, path_manager: PathManager):
        self.path_manager = path_manager
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for your app"""
        return {
            "storage": {
                "type": "json",
                "file_path": str(self.path_manager.default_data_file)
            },
            "your_feature": {
                "enabled": True,
                "setting1": "default_value",
                "setting2": 10
            }
            # Add your app-specific config sections
        }
    
    # Copy load_config, save_config methods from Note Manager
    # Add your app-specific config getters
```

---

## Backup System Implementation

### Step 1: Copy Backup Infrastructure (No Changes Needed)

```python
# your_project/backup/base.py
# Copy entire file from note_manager/backup/base.py
# This is generic and works for any project

# your_project/backup/local_backup.py  
# Copy entire file from note_manager/backup/local_backup.py
# This is generic and works for any project

# your_project/backup/backup_manager.py
# Copy entire file from note_manager/backup/backup_manager.py
# This is generic and works for any project
```

### Step 2: Integrate Backup with Your Storage

```python
# your_project/storage/json_storage.py
from ..backup.backup_manager import BackupManager
from .base import StorageBackend

class JsonStorageBackend(StorageBackend):
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.backup_manager = BackupManager()  # Add backup support
    
    def save_your_data(self, data):
        """Save with backup support"""
        # Create backup before saving
        if self.file_path.exists():
            self.backup_manager.create_backup(self.file_path)
        
        try:
            # Save data
            with open(self.file_path, 'w') as f:
                json.dump([item.to_dict() for item in data], f, indent=2)
        except Exception as e:
            # Restore backup on failure
            if self.backup_manager.has_backups(self.file_path):
                self.backup_manager.restore_latest_backup(self.file_path)
            raise e
```

---

## Testing Strategy

### Step 1: Create Test Structure

```bash
tests/
├── test_config_management.py      # Infrastructure tests (copy & adapt)
├── test_core_logic.py             # Business logic tests
├── test_commands.py               # Command pattern tests  
├── test_storage.py                # Storage layer tests
├── test_backup_system.py          # Backup functionality tests
└── test_integration.py            # End-to-end tests
```

### Step 2: Copy and Adapt Config Management Tests

```python
# tests/test_config_management.py
# Copy the entire test file from Note Manager and adapt:

1. Change import statements to your project
2. Change PathManager app_dir_name in tests
3. Change config file names and default values
4. Update expected config structure
5. Keep all test patterns and error scenarios

# The testing patterns are universal:
- TestPathManager class structure
- TestAppConfigManager test methods
- Mock usage patterns
- Error simulation techniques
- Integration test approach
```

### Step 3: Create Core Business Logic Tests

```python
# tests/test_core_logic.py
import unittest
import tempfile
from unittest.mock import Mock, patch

from your_project.core.your_manager import YourManager
from your_project.storage.json_storage import JsonStorageBackend
from your_project.models.your_entity import YourEntity

class TestYourManagerCore(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(delete=False)
        self.storage = JsonStorageBackend(self.temp_file.name)
        self.manager = YourManager(self.storage)
    
    def test_add_entity_basic(self):
        """Test basic entity addition"""
        entity_id = self.manager.add_entity("Test content")
        self.assertEqual(entity_id, 1)
        
        entity = self.manager.get_entity(entity_id)
        self.assertIsNotNone(entity)
        self.assertEqual(entity.content, "Test content")
    
    # Add tests for all your core business operations
    # Follow the same patterns as Note Manager tests
```

### Step 4: Test Command Pattern

```python
# tests/test_commands.py
import unittest
from unittest.mock import Mock

from your_project.commands.your_commands import AddEntityCommand
from your_project.core.your_manager import YourManager

class TestCommands(unittest.TestCase):
    def setUp(self):
        self.mock_manager = Mock(spec=YourManager)
        self.add_command = AddEntityCommand(self.mock_manager)
    
    def test_add_entity_command_execution(self):
        """Test command execution delegates to manager"""
        self.mock_manager.add_entity.return_value = 1
        
        self.add_command.execute(content="test")
        
        self.mock_manager.add_entity.assert_called_once_with("test")
```

---

## Command Pattern Implementation

### Step 1: Copy Command Base Classes

```python
# your_project/commands/base.py
# Copy the entire file from note_manager/commands/base.py
# This is generic and works for any project
```

### Step 2: Create App-Specific Commands

```python
# your_project/commands/your_commands.py
from .base import Command
from ..core.your_manager import YourManager

class AddEntityCommand(Command):
    """Command to add a new entity"""
    
    def __init__(self, your_manager: YourManager):
        self.your_manager = your_manager
    
    def execute(self, content: str, **kwargs):
        """Add a new entity"""
        entity_id = self.your_manager.add_entity(content)
        print(f"✓ Entity added: {content}")
    
    def get_description(self) -> str:
        return "Add a new entity"

class ListEntitiesCommand(Command):
    """Command to list entities"""
    
    def __init__(self, your_manager: YourManager):
        self.your_manager = your_manager
    
    def execute(self, **kwargs):
        """List recent entities"""
        entities = self.your_manager.get_recent_entities()
        for entity in entities:
            print(f"{entity.id}: {entity.content}")
    
    def get_description(self) -> str:
        return "List recent entities"
```

### Step 3: Create Command Factory

```python
# your_project/commands/factories.py
from .base import CommandRegistry
from .your_commands import AddEntityCommand, ListEntitiesCommand
from ..di.container import DIContainer

def create_command_registry(container: DIContainer) -> CommandRegistry:
    """Create and configure command registry"""
    registry = CommandRegistry()
    
    # Register commands with DI container dependencies
    registry.register("add", lambda: container.get(AddEntityCommand))
    registry.register("list", lambda: container.get(ListEntitiesCommand))
    
    return registry
```

---

## Integration Patterns

### Step 1: CLI Integration with Commands

```python
# your_project/cli/main_cli.py
from ..commands.factories import create_command_registry
from ..di.container import DIContainer

class YourCLI:
    def __init__(self, container: DIContainer):
        self.command_registry = create_command_registry(container)
    
    def run(self, args):
        """Run CLI with command pattern"""
        if not args:
            self.show_help()
            return
        
        command_name = args[0]
        command_args = args[1:]
        
        try:
            self.command_registry.execute(command_name, *command_args)
        except ValueError as e:
            print(f"Error: {e}")
            self.show_help()
    
    def show_help(self):
        """Show available commands"""
        print("Available commands:")
        for name, command in self.command_registry.commands.items():
            print(f"  {name}: {command().get_description()}")
```

### Step 2: Error Handling and Transactions

```python
# your_project/core/your_manager.py
class YourManager:
    def __init__(self, storage: StorageBackend):
        self.storage = storage
    
    def add_entity_with_transaction(self, content: str) -> int:
        """Add entity with transaction support"""
        with self.storage.transaction():
            entities = self.storage.load_entities()
            
            new_entity = YourEntity(
                id=self._get_next_id(entities),
                content=content,
                timestamp=datetime.now().isoformat()
            )
            
            entities.append(new_entity)
            self.storage.save_entities(entities)
            
            return new_entity.id
    
    def _get_next_id(self, entities):
        """Get next sequential ID"""
        if not entities:
            return 1
        return max(entity.id for entity in entities) + 1
```

---

## Implementation Checklist

### Phase 1: Foundation (Day 1-2)
- [ ] Create modular directory structure
- [ ] Copy and adapt PathManager
- [ ] Copy DI container (no changes needed)
- [ ] Create project-specific ServiceConfigurator
- [ ] Create basic AppConfigManager
- [ ] Create 3-line entry points
- [ ] Test basic DI container functionality

### Phase 2: Core Business Logic (Day 3-4)
- [ ] Define your core entity models
- [ ] Create storage interface and implementation
- [ ] Implement main business logic manager
- [ ] Add backup system integration
- [ ] Write core business logic tests
- [ ] Test storage and backup functionality

### Phase 3: Command Pattern (Day 5-6)
- [ ] Copy command base classes
- [ ] Create app-specific commands
- [ ] Create command registry and factory
- [ ] Integrate CLI with command pattern
- [ ] Write command tests
- [ ] Test CLI integration

### Phase 4: Infrastructure Testing (Day 7-8)
- [ ] Copy and adapt config management tests
- [ ] Create backup system tests
- [ ] Write integration tests
- [ ] Add error scenario tests
- [ ] Validate all tests pass
- [ ] Document testing approach

### Phase 5: Polish and Documentation (Day 9-10)
- [ ] Add comprehensive error handling
- [ ] Create example configurations
- [ ] Write usage documentation
- [ ] Add performance tests if needed
- [ ] Create deployment scripts
- [ ] Validate complete system

---

## Key Adaptation Points

When transferring this architecture, focus on these customization areas:

### 1. **File and Directory Names**
- Change `.note-app-files` to `.your-app-files`
- Update config file names (`notes-config.json` → `your-app-config.json`)
- Modify default file paths

### 2. **Entity Models**
- Replace `Note` class with your domain entities
- Update field names and validation rules
- Adapt serialization methods

### 3. **Business Logic**
- Replace `NoteManager` with your core manager class
- Implement your domain-specific operations
- Add your business rules and validations

### 4. **Command Names**
- Replace note commands (`add`, `list`, `search`) with your operations
- Update command descriptions and help text
- Adapt argument parsing for your use cases

### 5. **Configuration Schema**
- Define your app-specific configuration sections
- Update default values and validation
- Add any external service configurations

### 6. **Test Data**
- Create test fixtures for your domain
- Update expected values in tests
- Add domain-specific edge cases

---

## Benefits of This Architecture

By following this approach, your new project will have:

✅ **Reliable Foundation**: Proven DI and config management  
✅ **Testable Code**: 90%+ test coverage from day one  
✅ **Data Safety**: Automatic backups and transaction support  
✅ **Extensible Design**: Easy to add new features and commands  
✅ **Error Resilience**: Graceful handling of edge cases  
✅ **Clean Code**: SOLID principles and clear separation of concerns  

The patterns are proven in production and will save weeks of architecture decisions and testing setup.

---

## Example Implementation Time

- **Simple CRUD app**: 2-3 days following this guide
- **Medium complexity app**: 5-7 days with custom business logic
- **Complex multi-feature app**: 10-14 days with full testing

The modular approach means you can implement incrementally and always have a working system.