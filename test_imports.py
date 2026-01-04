"""
Test script to verify all imports work correctly
"""

print("Testing imports...")

try:
    print("1. Testing standard library imports...")
    import csv
    import re
    import time
    import random
    from datetime import datetime
    print("   ✓ Standard library imports OK")
except ImportError as e:
    print(f"   ✗ Standard library import failed: {e}")
    exit(1)

try:
    print("2. Testing Playwright...")
    from playwright.sync_api import sync_playwright
    print("   ✓ Playwright import OK")
except ImportError as e:
    print(f"   ✗ Playwright not installed: {e}")
    print("   Run: python -m pip install playwright")
    exit(1)

try:
    print("3. Testing BeautifulSoup...")
    from bs4 import BeautifulSoup, Comment
    print("   ✓ BeautifulSoup import OK")
except ImportError as e:
    print(f"   ✗ BeautifulSoup not installed: {e}")
    print("   Run: python -m pip install beautifulsoup4")
    exit(1)

try:
    print("4. Testing project modules...")
    import config
    from content_cleaner import ContentCleaner
    from medium_scraper import MediumScraper
    from csv_exporter import CSVExporter
    print("   ✓ Project modules import OK")
except ImportError as e:
    print(f"   ✗ Project module import failed: {e}")
    exit(1)

print("\n" + "=" * 60)
print("All imports successful! ✓")
print("=" * 60)
print("\nYou can now run: python main.py")

