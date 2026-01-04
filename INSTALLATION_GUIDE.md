# Installation Guide

## Current Status

Your system shows Python in the Windows Store location, which means Python needs to be properly installed.

## Quick Setup

### Option 1: Install Python from python.org (Recommended)

1. **Download Python**:
   - Go to https://www.python.org/downloads/
   - Download the latest Python 3.x version for Windows

2. **Install Python**:
   - Run the installer
   - **CRITICAL**: Check the box "Add Python to PATH" at the bottom of the first screen
   - Click "Install Now"

3. **Verify Installation**:
   - Open a NEW PowerShell/Command Prompt window
   - Run: `python --version`
   - You should see something like: `Python 3.11.x`

4. **Install Dependencies**:
   ```powershell
   python -m pip install -r requirements.txt
   python -m playwright install chromium
   ```

5. **Run the Script**:
   ```powershell
   python main.py
   ```

### Option 2: Use the Setup Script

After installing Python properly:

1. Double-click `setup.bat` to install dependencies
2. Double-click `run.bat` to run the scraper

## Project Structure

The project has been refactored into a modular structure:

- **`main.py`** - Entry point, launches browser and orchestrates scraping
- **`config.py`** - All configuration settings (URLs, delays, timeouts)
- **`medium_scraper.py`** - Core scraping logic
- **`content_cleaner.py`** - Content cleaning utilities
- **`csv_exporter.py`** - CSV export functionality

## Testing

After installation, test imports:
```powershell
python test_imports.py
```

This will verify all dependencies are installed correctly.

## Troubleshooting

### "Python was not found"
- Python is not installed or not in PATH
- Install Python from python.org and check "Add Python to PATH"
- Restart your terminal after installation

### "Module not found"
- Run: `python -m pip install -r requirements.txt`

### "Playwright browser not found"
- Run: `python -m playwright install chromium`

### Import errors for project modules
- Make sure you're in the project directory
- All Python files should be in the same folder

## Configuration

Edit `config.py` to customize:
- Publication URL
- Headless mode (True/False)
- Delays and timeouts
- Output filename

