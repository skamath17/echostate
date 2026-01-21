# Testing Guide

## Required Packages

To test EchoState, you need to install:

### 1. Core Dependencies (Required)
These are needed for EchoState to function:
```bash
pip install numpy>=1.20.0
pip install sentence-transformers>=2.2.0
```

### 2. Testing Dependencies (Required for Tests)
```bash
pip install pytest>=7.0.0
```

### 3. Optional Development Dependencies
For code quality and coverage:
```bash
pip install pytest-cov>=4.0.0  # For test coverage reports
pip install black>=23.0.0      # For code formatting
pip install ruff>=0.1.0        # For linting
```

## Quick Setup

### Option 1: Install Everything at Once (Recommended)

```bash
# Install the package in editable mode with all dependencies
pip install -e ".[dev]"
```

This will install:
- ✅ Core dependencies (numpy, sentence-transformers)
- ✅ Dev dependencies (pytest, pytest-cov, black, ruff)
- ✅ The echostate package itself in editable mode

### Option 2: Manual Installation

```bash
# 1. Install core dependencies
pip install numpy sentence-transformers

# 2. Install testing dependencies
pip install pytest

# 3. Install the package in editable mode
pip install -e .
```

## Running Tests

### Run All Tests
```bash
pytest
```

### Run Specific Test Files
```bash
# Basic functionality tests
pytest tests/test_basic.py

# Error handling tests
pytest tests/test_errors.py

# History tests
pytest tests/test_history.py

# Snapshot tests
pytest tests/test_snapshots.py

# Search tests
pytest tests/test_search.py

# Integration tests
pytest tests/test_integration.py
```

### Run with Verbose Output
```bash
pytest -v
```

### Run with Coverage Report
```bash
pytest --cov=echostate --cov-report=html
```

This generates an HTML coverage report in `htmlcov/index.html`.

### Run a Specific Test
```bash
pytest tests/test_basic.py::TestBasicOperations::test_set_and_get -v
```

## Test Structure

The test suite is organized as follows:

- `tests/test_basic.py` - Basic operations (set, get, append, delete)
- `tests/test_errors.py` - Error handling and edge cases
- `tests/test_history.py` - History and event log functionality
- `tests/test_snapshots.py` - Snapshot and replay functionality
- `tests/test_search.py` - Semantic search functionality
- `tests/test_integration.py` - End-to-end integration tests

## Troubleshooting

### Issue: "No module named 'echostate'"

**Solution:** Install the package in editable mode:
```bash
pip install -e .
```

### Issue: "No module named 'pytest'"

**Solution:** Install pytest:
```bash
pip install pytest
```

### Issue: "No module named 'sentence_transformers'"

**Solution:** Install sentence-transformers:
```bash
pip install sentence-transformers
```

**Note:** The first time you install sentence-transformers, it will download the default embedding model (~90MB). This is normal and only happens once.

### Issue: Tests are slow

**Reason:** Semantic search tests require loading the embedding model, which can take a few seconds the first time.

**Solution:** This is expected behavior. The model is cached after the first load.

## Expected Test Results

When all tests pass, you should see output like:

```
tests/test_basic.py ................. [100%]
tests/test_errors.py ........ [100%]
tests/test_history.py ........ [100%]
tests/test_snapshots.py ........ [100%]
tests/test_search.py ........ [100%]
tests/test_integration.py .... [100%]

==================== 50 passed in X.XXs ====================
```

## Writing New Tests

When adding new tests:

1. Create test files in the `tests/` directory
2. Name them `test_*.py`
3. Use pytest conventions:
   - Test classes: `class TestSomething:`
   - Test functions: `def test_something():`
4. Use fixtures for common setup (see existing tests for examples)

Example:
```python
import pytest
import tempfile
import os
from echostate import EchoState

def test_my_feature():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    
    try:
        state = EchoState(persist=f"sqlite:///{db_path}")
        # Your test code here
        assert something == expected_value
    finally:
        state.close()
        if os.path.exists(db_path):
            os.unlink(db_path)
```

## Continuous Integration

For CI/CD pipelines, use:

```bash
# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest --cov=echostate --cov-report=xml

# Optional: Format check
black --check echostate/

# Optional: Lint check
ruff check echostate/
```
