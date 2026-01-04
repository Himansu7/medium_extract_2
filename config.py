"""
Configuration settings for Medium scraper
"""

# Target publication URL
PUBLICATION_URL = "https://medium.com/technogise/all"

# Browser settings
HEADLESS = False
VIEWPORT_WIDTH = 1920
VIEWPORT_HEIGHT = 1080
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

# Scraping settings
MAX_SCROLLS = 50  # Increased to handle more articles
SCROLL_DELAY_MIN = 0.5  # Reduced for faster scrolling
SCROLL_DELAY_MAX = 1.2  # Reduced for faster scrolling
SCROLL_DISTANCE_MULTIPLIER = 1.5  # Scroll more at once
ARTICLE_DELAY_MIN = 2.0
ARTICLE_DELAY_MAX = 4.0
BETWEEN_ARTICLES_DELAY_MIN = 3.0
BETWEEN_ARTICLES_DELAY_MAX = 6.0

# Timeout settings (in milliseconds)
PAGE_LOAD_TIMEOUT = 60000  # Increased for Cloudflare challenges
ELEMENT_WAIT_TIMEOUT = 20000
CLOUDFLARE_WAIT_TIMEOUT = 45000  # Time to wait for Cloudflare challenge (increased)
MAX_RETRIES = 3  # Number of retries for failed requests

# Output settings
OUTPUT_CSV = 'medium_articles.csv'
MAX_TAGS_PER_ARTICLE = 10

# Content cleaning settings
MIN_CONTENT_LENGTH = 100
MIN_TITLE_LENGTH = 5
MAX_TAG_LENGTH = 50

