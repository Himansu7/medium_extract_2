"""
Medium publication scraper using Playwright
Handles navigation, scrolling, and article extraction
"""

import time
import random
from playwright.sync_api import Page
from content_cleaner import ContentCleaner
import config


class MediumScraper:
    """Scrapes articles from Medium publication"""
    
    def __init__(self, page: Page):
        self.page = page
        self.cleaner = ContentCleaner()
        self.base_url = "https://medium.com"
        self.articles_data = []
        
    def human_delay(self, min_seconds, max_seconds):
        """Add random delay to mimic human behavior"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
    
    def human_mouse_movement(self):
        """Simulate natural mouse movements"""
        try:
            # Random mouse movement
            x = random.randint(50, config.VIEWPORT_WIDTH - 50)
            y = random.randint(50, config.VIEWPORT_HEIGHT - 50)
            self.page.mouse.move(x, y, steps=random.randint(5, 15))
            self.human_delay(0.1, 0.3)
        except:
            pass
    
    def human_scroll(self, distance=None):
        """Simulate human-like scrolling with variable speed"""
        try:
            if distance is None:
                distance = random.randint(300, 800)
            
            # Scroll with variable speed (smooth scroll)
            steps = random.randint(3, 8)
            step_distance = distance / steps
            
            for _ in range(steps):
                self.page.evaluate(f"window.scrollBy(0, {step_distance})")
                self.human_delay(0.05, 0.15)
        except:
            pass
    
    def simulate_reading(self, min_seconds=2, max_seconds=5):
        """Simulate human reading time on a page"""
        reading_time = random.uniform(min_seconds, max_seconds)
        # Occasional mouse movements while "reading"
        movements = random.randint(1, 3)
        for _ in range(movements):
            time.sleep(reading_time / movements)
            self.human_mouse_movement()
        
    def extract_article_links(self):
        """Extract all article links from the publication page"""
        print("Extracting article links...")
        article_links = set()
        scroll_attempts = 0
        max_scrolls = config.MAX_SCROLLS
        last_height = 0
        no_change_count = 0
        
        while scroll_attempts < max_scrolls:
            # Human-like scrolling with variable distance
            scroll_distance = random.randint(400, 800)
            self.human_scroll(scroll_distance)
            
            # Random mouse movement occasionally
            if random.random() < 0.3:  # 30% chance
                self.human_mouse_movement()
            
            # Variable delay to mimic reading/browsing
            self.human_delay(config.SCROLL_DELAY_MIN, config.SCROLL_DELAY_MAX)
            
            # Occasionally pause longer (like reading an article preview)
            if random.random() < 0.2:  # 20% chance
                self.human_delay(1.5, 3.0)
            
            # Get current scroll height
            current_height = self.page.evaluate("document.body.scrollHeight")
            scroll_position = self.page.evaluate("window.pageYOffset + window.innerHeight")
            
            # Find all article links with multiple strategies
            # Strategy 1: Links in article elements
            article_elements = self.page.query_selector_all('article a[href*="/technogise/"]')
            for element in article_elements:
                href = element.get_attribute('href')
                if href:
                    # Clean the href
                    if href.startswith('/'):
                        href = f"{self.base_url}{href}"
                    elif not href.startswith('http'):
                        continue
                    
                    # Filter out non-article links
                    if '/technogise/' in href and not any(exclude in href for exclude in [
                        '/tag/', '/search', '/about', '/members', '/archive', 
                        '/latest', '/top', '/followers', '/following'
                    ]):
                        # Check if it looks like an article URL (has a slug)
                        parts = href.split('/')
                        if len(parts) >= 4 and parts[-1] and parts[-1] != 'technogise':
                            article_links.add(href)
            
            # Strategy 2: Post preview links
            preview_links = self.page.query_selector_all('[data-testid="post-preview-title"] a, h2 a, h3 a')
            for link in preview_links:
                href = link.get_attribute('href')
                if href and '/technogise/' in href:
                    if href.startswith('/'):
                        href = f"{self.base_url}{href}"
                    if href.startswith('http') and not any(exclude in href for exclude in [
                        '/tag/', '/search', '/about', '/members'
                    ]):
                        article_links.add(href)
            
            # Check if we've reached the bottom (more aggressive check)
            if abs(current_height - last_height) < 10:
                no_change_count += 1
                if no_change_count >= 2:  # Reduced from 3 to 2 for faster detection
                    break
            else:
                no_change_count = 0
            
            last_height = current_height
            scroll_attempts += 1
            
            # Check if we're at the bottom
            if scroll_position >= current_height - 100:
                no_change_count += 1
                if no_change_count >= 2:  # Reduced from 3 to 2
                    break
            
            # Only print every 5 scrolls to reduce output noise
            if scroll_attempts % 5 == 0 or scroll_attempts == 1:
                print(f"Found {len(article_links)} articles so far... (scroll {scroll_attempts}/{max_scrolls})")
        
        print(f"Total unique articles found: {len(article_links)}")
        return list(article_links)
    
    def _handle_cloudflare_challenge(self):
        """Wait for Cloudflare challenge to complete"""
        try:
            # Wait a moment for page to load
            self.human_delay(1, 2)
            
            # Check if we're on a Cloudflare challenge page
            page_title = self.page.title()
            page_url = self.page.url
            
            # Check for Cloudflare indicators
            is_challenge = (
                'Just a moment' in page_title or 
                'challenges.cloudflare.com' in page_url or
                'cf-browser-verification' in self.page.content().lower()
            )
            
            if is_challenge:
                print("  ⚠ Cloudflare challenge detected, waiting...")
                
                # Try to find and click the checkbox if it exists (human-like)
                try:
                    # Look for the Cloudflare checkbox
                    checkbox = self.page.query_selector('input[type="checkbox"], .cb-lb, [data-ray]')
                    if checkbox:
                        print("  → Clicking Cloudflare checkbox...")
                        # Move mouse to checkbox first (human behavior)
                        box = checkbox.bounding_box()
                        if box:
                            self.page.mouse.move(
                                box['x'] + box['width'] / 2,
                                box['y'] + box['height'] / 2,
                                steps=random.randint(5, 10)
                            )
                            self.human_delay(0.5, 1.0)
                        checkbox.click()
                        self.human_delay(2, 4)  # Wait after clicking
                except:
                    pass
                
                # Wait for the challenge to complete (up to 45 seconds)
                max_wait = config.CLOUDFLARE_WAIT_TIMEOUT
                waited = 0
                check_interval = 2000  # Check every 2 seconds
                
                while waited < max_wait:
                    try:
                        current_title = self.page.title()
                        current_url = self.page.url
                        
                        # Check if we've passed the challenge
                        if ('Just a moment' not in current_title and 
                            'challenges.cloudflare.com' not in current_url):
                            print("  ✓ Cloudflare challenge passed")
                            self.human_delay(2, 3)
                            return True
                        
                        # Small delay before next check
                        self.human_delay(2, 2.5)
                        waited += 2500
                        
                        # Show progress
                        if waited % 10000 == 0:
                            print(f"  ⏳ Still waiting... ({waited/1000:.0f}s)")
                            
                    except Exception as e:
                        # If page is closed or error, break
                        if 'closed' in str(e).lower() or 'target' in str(e).lower():
                            return False
                        continue
                
                # Final check
                try:
                    final_title = self.page.title()
                    if 'Just a moment' not in final_title:
                        print("  ✓ Cloudflare challenge passed (final check)")
                        return True
                    else:
                        print("  ✗ Cloudflare challenge timeout")
                        return False
                except:
                    return False
            return True
        except Exception as e:
            error_msg = str(e).lower()
            if 'closed' in error_msg or 'target' in error_msg:
                return False
            print(f"  ⚠ Error handling Cloudflare: {str(e)[:50]}")
            return False
    
    def extract_article_data(self, article_url, retry_count=0):
        """Extract data from a single article page"""
        try:
            print(f"\nScraping: {article_url}")
            
            # Navigate to the page with retry logic
            try:
                # Use referer to make it look more natural
                self.page.goto(
                    article_url, 
                    wait_until='domcontentloaded',
                    timeout=config.PAGE_LOAD_TIMEOUT,
                    referer='https://medium.com/'
                )
            except Exception as e:
                error_msg = str(e).lower()
                # Check if browser was closed
                if 'closed' in error_msg or 'target' in error_msg:
                    print("  ✗ Browser was closed")
                    return None
                    
                if retry_count < config.MAX_RETRIES:
                    print(f"  ⚠ Navigation failed, retrying ({retry_count + 1}/{config.MAX_RETRIES})...")
                    self.human_delay(3, 5)
                    return self.extract_article_data(article_url, retry_count + 1)
                else:
                    print(f"  ✗ Navigation failed after {config.MAX_RETRIES} retries")
                    return None
            
            # Simulate human landing on article page
            self.human_delay(2, 4)
            self.human_mouse_movement()
            self.human_delay(1, 2)
            
            # Handle Cloudflare challenge
            if not self._handle_cloudflare_challenge():
                if retry_count < config.MAX_RETRIES:
                    print(f"  ⚠ Cloudflare challenge not resolved, retrying ({retry_count + 1}/{config.MAX_RETRIES})...")
                    self.human_delay(5, 8)
                    return self.extract_article_data(article_url, retry_count + 1)
                else:
                    print("  ✗ Could not bypass Cloudflare challenge")
                    return None
            
            # Simulate reading the article (human behavior)
            self.simulate_reading(2, 4)
            
            # Random mouse movement while "reading"
            if random.random() < 0.5:
                self.human_mouse_movement()
            
            self.human_delay(config.ARTICLE_DELAY_MIN, config.ARTICLE_DELAY_MAX)
            
            # Check if we're still on a challenge page
            current_title = self.page.title()
            if 'Just a moment' in current_title:
                print("  ⚠ Still on Cloudflare challenge page")
                if retry_count < config.MAX_RETRIES:
                    self.human_delay(5, 8)
                    return self.extract_article_data(article_url, retry_count + 1)
                return None
            
            # Wait for article content to load with multiple fallbacks
            try:
                self.page.wait_for_selector('article', timeout=config.ELEMENT_WAIT_TIMEOUT)
            except:
                try:
                    self.page.wait_for_selector('main', timeout=10000)
                except:
                    # Try waiting for any content
                    try:
                        self.page.wait_for_load_state('networkidle', timeout=10000)
                    except:
                        pass
            
            self.human_delay(1, 2)
            
            # Human-like scroll to trigger lazy loading (simulate reading)
            self.human_scroll(random.randint(200, 500))
            self.human_delay(0.8, 1.5)
            
            # Occasionally scroll back up a bit (like re-reading)
            if random.random() < 0.3:
                self.page.evaluate("window.scrollBy(0, -100)")
                self.human_delay(0.5, 1.0)
            
            # Extract title
            title = self._extract_title()
            if not title:
                # Check if we're on an error or challenge page
                page_text = self.page.evaluate("document.body.innerText")
                if 'verify' in page_text.lower() or 'challenge' in page_text.lower():
                    if retry_count < config.MAX_RETRIES:
                        print(f"  ⚠ Challenge page detected, retrying ({retry_count + 1}/{config.MAX_RETRIES})...")
                        self.human_delay(5, 8)
                        return self.extract_article_data(article_url, retry_count + 1)
                print(f"Warning: Could not find title for {article_url}")
                return None
            
            # Extract author name
            author = self._extract_author()
            
            # Extract publication date
            pub_date = self._extract_publication_date()
            
            # Extract tags
            tags = self._extract_tags()
            
            # Extract article content (as HTML/rich text)
            content_html = self._extract_content()
            if not content_html or len(content_html) < config.MIN_CONTENT_LENGTH:
                print(f"Warning: Could not find sufficient content for {article_url}")
                return None
            
            # Clean the content
            content_html = self.cleaner.clean_html_content(content_html)
            
            if not content_html or len(content_html) < 50:
                print(f"Warning: Content too short after cleaning for {article_url}")
                return None
            
            # Join tags with comma
            tags_str = ", ".join(tags[:config.MAX_TAGS_PER_ARTICLE])
            
            article_data = {
                'title': title,
                'content': content_html,
                'author': author,
                'publication_date': pub_date,
                'tags': tags_str,
                'url': article_url
            }
            
            print(f"✓ Extracted: {title[:50]}...")
            return article_data
            
        except Exception as e:
            error_msg = str(e).lower()
            
            # Check if browser/page was closed
            if 'closed' in error_msg or 'target' in error_msg:
                print(f"  ✗ Browser/page was closed")
                return None
            
            # Check if it's a timeout or connection error that we can retry
            if retry_count < config.MAX_RETRIES and (
                'timeout' in error_msg or 
                'navigation' in error_msg or
                'network' in error_msg
            ):
                print(f"  ⚠ Error occurred, retrying ({retry_count + 1}/{config.MAX_RETRIES}): {str(e)[:50]}...")
                self.human_delay(5, 8)
                return self.extract_article_data(article_url, retry_count + 1)
            else:
                print(f"  ✗ Error scraping: {str(e)[:80]}")
                return None
    
    def _extract_title(self):
        """Extract article title"""
        title_selectors = [
            'h1[data-testid="storyTitle"]',
            'h1.pw-post-title',
            'h1[class*="title"]',
            'article h1',
            'h1',
            '[data-testid="storyTitle"]'
        ]
        for selector in title_selectors:
            try:
                title_elem = self.page.query_selector(selector)
                if title_elem:
                    title = self.cleaner.clean_text(title_elem.inner_text())
                    if title and len(title) >= config.MIN_TITLE_LENGTH:
                        return title
            except:
                continue
        return ""
    
    def _extract_author(self):
        """Extract author name"""
        author_selectors = [
            '[data-testid="authorName"]',
            'a[data-action="show-user-card"]',
            'a[data-action*="user"]',
            '.p-author-name',
            'a[rel="author"]',
            'article a[href*="/@"]'
        ]
        for selector in author_selectors:
            try:
                author_elem = self.page.query_selector(selector)
                if author_elem:
                    author_text = self.cleaner.clean_text(author_elem.inner_text())
                    if author_text and len(author_text) > 0 and len(author_text) < 100:
                        return author_text
            except:
                continue
        return ""
    
    def _extract_publication_date(self):
        """Extract publication date"""
        date_selectors = [
            '[data-testid="storyPublishDate"]',
            '[data-testid="storyPublishDate"] time',
            'time[datetime]',
            'time',
            '[data-testid="storyPublishDate"] span'
        ]
        for selector in date_selectors:
            try:
                date_elem = self.page.query_selector(selector)
                if date_elem:
                    pub_date = (date_elem.get_attribute('datetime') or 
                               date_elem.get_attribute('title') or 
                               date_elem.get_attribute('aria-label') or
                               date_elem.inner_text())
                    pub_date = self.cleaner.clean_text(pub_date)
                    if pub_date:
                        return pub_date
            except:
                continue
        return ""
    
    def _extract_tags(self):
        """Extract article tags"""
        tags = []
        tag_selectors = [
            'a[href*="/tag/"]',
            '[data-testid="tag"]',
            'a[href^="/tag/"]',
            '.tags a'
        ]
        for selector in tag_selectors:
            try:
                tag_elements = self.page.query_selector_all(selector)
                for tag_elem in tag_elements:
                    tag_text = self.cleaner.clean_text(tag_elem.inner_text())
                    # Filter valid tags
                    if (tag_text and tag_text not in tags and 
                        len(tag_text) < config.MAX_TAG_LENGTH and 
                        len(tag_text) > 0 and
                        tag_text.lower() not in ['tag', 'tags', 'more']):
                        tags.append(tag_text)
            except:
                continue
        return tags
    
    def _extract_content(self):
        """Extract article content as HTML"""
        content_selectors = [
            'article section[data-name="articleBody"]',
            'article [data-testid="post-content"]',
            'article .postArticle-content',
            'article section',
            'article',
            '[data-testid="post-content"]',
            '.postArticle-content',
            'section[data-name="articleBody"]',
            'main article'
        ]
        
        for selector in content_selectors:
            try:
                content_elem = self.page.query_selector(selector)
                if content_elem:
                    content_html = content_elem.inner_html()
                    if content_html and len(content_html) > config.MIN_CONTENT_LENGTH:
                        return content_html
            except:
                continue
        return ""
    
    def scrape_publication(self, publication_url):
        """Main scraping function"""
        try:
            # Navigate to publication page
            print(f"Navigating to: {publication_url}")
            self.page.goto(
                publication_url, 
                wait_until='domcontentloaded',
                timeout=config.PAGE_LOAD_TIMEOUT
            )
            
            # Simulate human landing on page - look around
            self.human_delay(2, 4)
            self.human_mouse_movement()
            self.human_delay(1, 2)
            
            # Handle Cloudflare challenge on initial page
            self._handle_cloudflare_challenge()
            
            # Simulate reading the page before scrolling
            self.simulate_reading(2, 4)
            
            # Extract all article links
            article_links = self.extract_article_links()
            
            if not article_links:
                print("No articles found!")
                return []
            
            print(f"\nStarting to scrape {len(article_links)} articles...")
            
            # Scrape each article
            for i, article_url in enumerate(article_links, 1):
                print(f"\n[{i}/{len(article_links)}] Processing article...")
                article_data = self.extract_article_data(article_url)
                
                if article_data:
                    self.articles_data.append(article_data)
                
                # Human-like behavior between articles
                if i < len(article_links):
                    # Simulate thinking/deciding which article to read next
                    self.human_delay(config.BETWEEN_ARTICLES_DELAY_MIN, config.BETWEEN_ARTICLES_DELAY_MAX)
                    
                    # Random mouse movement (like moving cursor)
                    if random.random() < 0.4:
                        self.human_mouse_movement()
                    
                    # Occasionally pause longer (like taking a break)
                    if random.random() < 0.1:  # 10% chance
                        self.human_delay(3, 6)
            
            print(f"\n✓ Successfully scraped {len(self.articles_data)} articles")
            return self.articles_data
            
        except Exception as e:
            print(f"Error during scraping: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def scrape_articles_from_links(self, article_links, exporter=None):
        """Scrape articles from a pre-collected list of links with incremental saving"""
        if not article_links:
            print("No article links provided!")
            return []
        
        print(f"\nStarting to scrape {len(article_links)} articles...")
        
        # Scrape each article
        for i, article_url in enumerate(article_links, 1):
            print(f"\n[{i}/{len(article_links)}] Processing article...")
            
            try:
                article_data = self.extract_article_data(article_url)
                
                if article_data:
                    self.articles_data.append(article_data)
                    
                    # Incremental save if exporter provided
                    if exporter:
                        exporter.append(article_data)
                        print(f"  ✓ Saved to CSV ({len(self.articles_data)} total)")
                
            except Exception as e:
                error_msg = str(e).lower()
                if 'closed' in error_msg or 'target' in error_msg:
                    print(f"  ✗ Browser was closed - stopping scraping")
                    break
                else:
                    print(f"  ✗ Error: {str(e)[:80]}")
            
            # Human-like behavior between articles
            if i < len(article_links):
                # Simulate thinking/deciding which article to read next
                self.human_delay(config.BETWEEN_ARTICLES_DELAY_MIN, config.BETWEEN_ARTICLES_DELAY_MAX)
                
                # Random mouse movement (like moving cursor)
                if random.random() < 0.4:
                    self.human_mouse_movement()
                
                # Occasionally pause longer (like taking a break)
                if random.random() < 0.1:  # 10% chance
                    self.human_delay(3, 6)
        
        print(f"\n✓ Successfully scraped {len(self.articles_data)} articles")
        return self.articles_data

