# Medium Publication Scraper for Webflow

This project scrapes all articles from a Medium publication and exports them to a CSV file that can be imported into Webflow CRM. It handles images, videos (YouTube embeds), and cleans content by removing ads, buttons, and Medium-specific prompts.

## Project Structure

```
Medium-To-Webflow/
├── scrape_medium_publication.py  # Main scraper script
├── prepare_webflow_csv.py         # Post-processing script for Webflow
├── test_single_article.py         # Test script for single article
├── config.py                      # Configuration settings
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## Features

- ✅ Scrapes all articles from a Medium publication
- ✅ Extracts: title, content (as rich text/HTML), author, publication date, and tags
- ✅ Handles images with proper src attributes and styling
- ✅ Captures and formats YouTube video embeds for Webflow
- ✅ Cleans content by removing:
  - Ad banners and sponsored content
  - Buttons (save, listen, follow, share, etc.)
  - Medium-specific follow prompts ("Get stories in your inbox", etc.)
  - Image-related text ("click the image to open", etc.)
  - Author photos
  - Empty elements
  - All class attributes (for Webflow compatibility)
- ✅ Formats code blocks with readable styling
- ✅ Human-like behavior with random delays
- ✅ Cloudflare bypass using stealth mode
- ✅ Exports to CSV format compatible with Webflow CRM

## Prerequisites

- Python 3.8 or higher
- Internet connection
- 2-4 GB free disk space (for Playwright browsers)

## Installation Guide

### Step 1: Set Up Virtual Machine (Optional but Recommended)

If you're using a virtual machine, ensure it has:
- At least 2 GB RAM
- 10 GB free disk space
- Network connectivity
- Python 3.8+ installed

**For Windows VM:**
- Use Windows 10/11 or Windows Server
- Enable virtualization in BIOS if needed

**For Linux VM:**
- Ubuntu 20.04+ or similar distribution
- Ensure Python 3 is installed: `python3 --version`

### Step 2: Install Python

**Windows:**
1. Download Python from [python.org](https://www.python.org/downloads/)
2. **Important**: During installation, check "Add Python to PATH"
3. Verify installation:
   ```bash
   python --version
   ```
   Should show Python 3.8 or higher

**Linux:**
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-pip python3-venv

# Verify
python3 --version
```

**macOS:**
```bash
# Using Homebrew
brew install python3

# Or download from python.org
python3 --version
```

### Step 3: Create Virtual Environment (Recommended)

Creating a virtual environment isolates project dependencies:

**Windows:**
```bash
# Navigate to project directory
cd Medium-To-Webflow

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate
```

**Linux/macOS:**
```bash
# Navigate to project directory
cd Medium-To-Webflow

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt when activated.

### Step 4: Install Python Dependencies

With the virtual environment activated:

**Windows:**
```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

**Linux/macOS:**
```bash
# Upgrade pip first
python3 -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

This will install:
- `playwright` - Browser automation
- `playwright-stealth` - Cloudflare bypass
- `beautifulsoup4` - HTML parsing
- `lxml` - XML/HTML parser

### Step 5: Install Playwright Browsers

Playwright needs browser binaries to run:

**Windows:**
```bash
python -m playwright install chromium
```

**Linux/macOS:**
```bash
python3 -m playwright install chromium
```

**Note:** This downloads ~200-300 MB of browser files. On Linux, you may also need system dependencies:
```bash
# Ubuntu/Debian
sudo apt-get install -y \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2
```

### Step 6: Verify Installation

Test that everything is installed correctly:

**Windows:**
```bash
python -c "import playwright; print('Playwright installed successfully!')"
python -c "from playwright_stealth import stealth_sync; print('Stealth mode available!')"
python -c "from bs4 import BeautifulSoup; print('BeautifulSoup installed!')"
```

**Linux/macOS:**
```bash
python3 -c "import playwright; print('Playwright installed successfully!')"
python3 -c "from playwright_stealth import stealth_sync; print('Stealth mode available!')"
python3 -c "from bs4 import BeautifulSoup; print('BeautifulSoup installed!')"
```

All commands should print success messages without errors.

## Configuration

Edit `config.py` to customize settings:

```python
# Target publication URL
PUBLICATION_URL = "https://medium.com/technogise/all"

# Browser settings
HEADLESS = False  # Set to True to run browser in background

# Scraping settings
MAX_SCROLLS = 200  # Maximum scroll attempts
SCROLL_DELAY_MIN = 0.5  # Minimum delay between scrolls (seconds)
SCROLL_DELAY_MAX = 1.2  # Maximum delay between scrolls (seconds)
ARTICLE_DELAY_MIN = 2.0  # Minimum delay when scraping each article
ARTICLE_DELAY_MAX = 4.0  # Maximum delay when scraping each article

# Output settings
OUTPUT_CSV = 'medium_articles.csv'
```

## Usage

### Option 1: Test Single Article (Recommended First Step)

Test the scraper on a single article to verify everything works:

**Windows:**
```bash
# Make sure virtual environment is activated
venv\Scripts\activate

# Run test
python test_single_article.py
```

**Linux/macOS:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run test
python3 test_single_article.py
```

This will:
1. Scrape the test article (Piyuri Sahu profile)
2. Export to `test_single_article.csv`
3. Verify images and videos are captured correctly

**Expected Output:**
```
Testing article: Technogiser Profiles: Piyuri Sahu
Scraping: https://medium.com/technogise/technogiser-profiles-piyuri-sahu-6576713d84cf
Successfully scraped article!
Images found in HTML: 1
Videos found in HTML: 1
Exported to test_single_article.csv
```

### Option 2: Scrape All Articles

Once the test works, scrape all articles from the publication:

**Windows:**
```bash
# Make sure virtual environment is activated
venv\Scripts\activate

# Run scraper
python scrape_medium_publication.py
```

**Linux/macOS:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run scraper
python3 scrape_medium_publication.py
```

**What happens:**
1. Opens a browser window (unless `HEADLESS = True`)
2. Navigates to the Medium publication
3. Scrolls to the end of the page to collect all article links
4. Visits each article one by one and extracts:
   - Title
   - Full HTML content (with images and videos)
   - Author name
   - Publication date
   - Tags
5. Exports everything to `medium_articles.csv`

**Time Estimate:**
- ~2-5 seconds per article
- For 150 articles: ~5-12 minutes total

### Option 3: Prepare CSV for Webflow Import

After scraping, run the post-processing script to clean content specifically for Webflow:

**Windows:**
```bash
# Make sure virtual environment is activated
venv\Scripts\activate

# Run Webflow preparation
python prepare_webflow_csv.py
```

**Linux/macOS:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run Webflow preparation
python3 prepare_webflow_csv.py
```

This will:
1. Read `medium_articles.csv`
2. Apply additional cleaning:
   - Remove all class attributes
   - Format code blocks with readable styling
   - Ensure video iframes use embed URLs
   - Remove Share buttons and follow prompts
   - Clean up images for Webflow compatibility
3. Export to `medium_articles_webflowReady.csv`

**Expected Output:**
```
Reading medium_articles.csv...
Found 152 articles. Cleaning for Webflow...
Cleaning article 1/152: Code coverage — Yay or Nay?...
...
Writing cleaned data to medium_articles_webflowReady.csv...
✓ Successfully created medium_articles_webflowReady.csv with 152 cleaned articles
```

## Complete Workflow Example

Here's the complete workflow from start to finish:

```bash
# 1. Navigate to project directory
cd Medium-To-Webflow

# 2. Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 3. Test with single article first
python test_single_article.py  # or python3 on Linux/macOS

# 4. If test succeeds, scrape all articles
python scrape_medium_publication.py  # or python3 on Linux/macOS

# 5. Prepare CSV for Webflow
python prepare_webflow_csv.py  # or python3 on Linux/macOS

# 6. Import medium_articles_webflowReady.csv into Webflow CRM
```

## Output Files

### `medium_articles.csv`
Raw scraped data with all articles. Contains:
- `blog title` - Article title
- `blog content as rich text` - Full HTML content
- `author name as plaintext` - Author name
- `publication date` - Publication date (e.g., "Aug 8, 2018")
- `tags` - Comma-separated tags

### `medium_articles_webflowReady.csv`
Cleaned and formatted data ready for Webflow import. Additional cleaning:
- All class attributes removed
- Code blocks formatted with readable styling
- Video iframes use embed URLs (`youtube.com/embed/VIDEO_ID`)
- Share buttons and follow prompts removed
- Images optimized for Webflow

### `test_single_article.csv`
Test output from `test_single_article.py` for verification.

## Importing into Webflow

1. Log into your Webflow account
2. Go to CMS Collections
3. Create or select a collection for blog posts
4. Ensure fields match:
   - `blog title` (Plain Text)
   - `blog content as rich text` (Rich Text)
   - `author name as plaintext` (Plain Text)
   - `publication date` (Date)
   - `tags` (Plain Text or Tags)
5. Click "Import" and upload `medium_articles_webflowReady.csv`
6. Map the CSV columns to your collection fields
7. Import and verify content

**Note:** Videos will appear as iframes. If they don't display correctly, you may need to manually embed them using Webflow's native video embed component.

## Troubleshooting

### Issue: "Python was not found"
**Solution:**
- Windows: Reinstall Python and check "Add Python to PATH"
- Linux: Install Python: `sudo apt install python3`
- Try `python3` instead of `python`

### Issue: "playwright-stealth not available"
**Solution:**
```bash
pip install playwright-stealth
# or
pip3 install playwright-stealth
```

### Issue: "Browser not found" or Playwright errors
**Solution:**
```bash
# Reinstall browsers
python -m playwright install chromium
# or
python3 -m playwright install chromium
```

### Issue: Cloudflare blocking
**Solution:**
- The script includes stealth mode and automatic Cloudflare detection
- If still blocked, increase delays in `config.py`
- Try running with `HEADLESS = False` to see what's happening

### Issue: "No articles found"
**Solution:**
- Check `PUBLICATION_URL` in `config.py` is correct
- Ensure the URL ends with `/all` (e.g., `https://medium.com/technogise/all`)
- Verify internet connection

### Issue: Images not showing in Webflow
**Solution:**
- Images should have absolute URLs (starting with `https://`)
- Check that `prepare_webflow_csv.py` was run
- Verify images have `src` attribute and styling

### Issue: Videos not displaying in Webflow
**Solution:**
- Videos use embed URLs (`youtube.com/embed/VIDEO_ID`)
- If iframes don't work, manually embed using Webflow's video component
- Check that iframe has proper attributes (width, height, allowfullscreen)

### Issue: Encoding errors on Windows
**Solution:**
- Ensure CSV files are opened with UTF-8 encoding
- Use a text editor that supports UTF-8 (VS Code, Notepad++)

## Advanced Configuration

### Running in Headless Mode

Edit `config.py`:
```python
HEADLESS = True  # Browser runs in background
```

### Adjusting Scrolling Speed

Edit `config.py`:
```python
SCROLL_DELAY_MIN = 0.3  # Faster scrolling
SCROLL_DELAY_MAX = 0.8
MAX_SCROLLS = 300  # More scroll attempts for large publications
```

### Handling Large Publications

For publications with 200+ articles:
1. Increase `MAX_SCROLLS` in `config.py`
2. Increase `CLOUDFLARE_WAIT_TIMEOUT` if Cloudflare challenges occur
3. Consider running in headless mode to save resources

## Notes

- The script includes delays to mimic human behavior and avoid rate limiting
- Content is cleaned to be compatible with Webflow CRM requirements
- The script handles errors gracefully and continues with the next article if one fails
- All settings are centralized in `config.py` for easy customization
- Images and videos are preserved with proper formatting for Webflow
- Code blocks are formatted with readable styling (monospace font, reduced size)

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Verify all dependencies are installed correctly
3. Test with `test_single_article.py` first
4. Check that the publication URL is correct and accessible

## License

This project is provided as-is for educational and personal use.
