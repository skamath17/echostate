# Setup Guide

## Quick Start with Virtual Environment

### Step 1: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
```

**Linux/Mac:**
```bash
python3 -m venv venv
```

### Step 2: Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
venv\Scripts\activate.bat
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt when activated.

### Step 3: Install Dependencies

```bash
# Install everything (recommended)
pip install -e ".[dev]"
```

This installs:
- Core dependencies (numpy, sentence-transformers)
- Development dependencies (pytest, black, ruff)
- The echostate package in editable mode

### Step 4: Verify Installation

```bash
# Check that echostate is installed
python -c "import echostate; print(echostate.__version__)"

# Run tests
pytest tests/test_basic.py -v
```

## Complete Setup Commands (Copy-Paste)

**Windows PowerShell:**
```powershell
# Create venv
python -m venv venv

# Activate venv
.\venv\Scripts\Activate.ps1

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest -v
```

**Linux/Mac:**
```bash
# Create venv
python3 -m venv venv

# Activate venv
source venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest -v
```

## Deactivating Virtual Environment

When you're done working:
```bash
deactivate
```

## Why Use a Virtual Environment?

✅ **Isolation** - Keeps project dependencies separate from system Python  
✅ **Reproducibility** - Same environment every time  
✅ **Clean** - Easy to delete and recreate (`rm -rf venv`)  
✅ **Best Practice** - Standard Python development practice  

## Troubleshooting

### Issue: "Activate.ps1 cannot be loaded"

**Windows PowerShell Error:** Script execution is disabled

**Solution:** Run PowerShell as Administrator and execute:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try activating again:
```powershell
.\venv\Scripts\Activate.ps1
```

### Issue: "python: command not found"

**Solution:** Use `python3` instead of `python`:
```bash
python3 -m venv venv
```

### Issue: "pip: command not found"

**Solution:** Upgrade pip first:
```bash
python -m pip install --upgrade pip
```

## Virtual Environment Files

The `venv/` directory contains:
- Python interpreter
- Installed packages
- Activation scripts

**Important:** Add `venv/` to `.gitignore` (don't commit it to git)

## Alternative: Using conda

If you prefer conda:

```bash
# Create conda environment
conda create -n echostate python=3.8

# Activate
conda activate echostate

# Install dependencies
pip install -e ".[dev]"
```

## Next Steps

After setup:
1. ✅ Run tests: `pytest -v`
2. ✅ Try the example: `python examples/basic_usage.py`
3. ✅ Read the manual: `MANUAL.md`
4. ✅ Start developing!
