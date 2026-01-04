"""
Phase 1: Collect all article links from the publication
Separated from scraping to avoid Cloudflare issues
"""

import json
import time
import random
from playwright.sync_api import Page
import config


class LinkCollector:
    """Collects all article links from Medium publication"""
    
    def __init__(self, page: Page):
        self.page = page
        self.base_url = "https://medium.com"
        
    def human_delay(self, min_seconds, max_seconds):
        """Add random delay to mimic human behavior"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
    
    def human_scroll(self, distance=None):
        """Simulate human-like scrolling"""
        try:
            if distance is None:
                distance = random.randint(400, 800)
            
            steps = random.randint(3, 8)
            step_distance = distance / steps
            
            for _ in range(steps):
                self.page.evaluate(f"window.scrollBy(0, {step_distance})")
                self.human_delay(0.05, 0.15)
        except:
            pass
    
    def collect_links(self, publication_url, output_file='article_links.json'):
        """Collect all article links and save to file"""
        print("\n" + "=" * 60)
        print("PHASE 1: Collecting Article Links")
        print("=" * 60)
        
        try:
            # Navigate to publication page
            print(f"\nNavigating to: {publication_url}")
            self.page.goto(
                publication_url, 
                wait_until='domcontentloaded',
                timeout=config.PAGE_LOAD_TIMEOUT
            )
            
            self.human_delay(3, 5)
            
            # Handle Cloudflare if present
            self._handle_cloudflare()
            
            print("\nScrolling to collect all article links...")
            article_links = set()
            scroll_attempts = 0
            max_scrolls = config.MAX_SCROLLS
            last_height = 0
            no_change_count = 0
            
            while scroll_attempts < max_scrolls:
                # Human-like scroll
                self.human_scroll()
                self.human_delay(config.SCROLL_DELAY_MIN, config.SCROLL_DELAY_MAX)
                
                # Get current scroll height
                current_height = self.page.evaluate("document.body.scrollHeight")
                scroll_position = self.page.evaluate("window.pageYOffset + window.innerHeight")
                
                # Find all article links
                article_elements = self.page.query_selector_all('article a[href*="/technogise/"]')
                for element in article_elements:
                    href = element.get_attribute('href')
                    if href:
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        elif not href.startswith('http'):
                            continue
                        
                        if '/technogise/' in href and not any(exclude in href for exclude in [
                            '/tag/', '/search', '/about', '/members', '/archive', 
                            '/latest', '/top', '/followers', '/following'
                        ]):
                            parts = href.split('/')
                            if len(parts) >= 4 and parts[-1] and parts[-1] != 'technogise':
                                # Remove query parameters for cleaner URLs
                                clean_url = href.split('?')[0]
                                article_links.add(clean_url)
                
                # Also check preview links
                preview_links = self.page.query_selector_all('[data-testid="post-preview-title"] a, h2 a, h3 a')
                for link in preview_links:
                    href = link.get_attribute('href')
                    if href and '/technogise/' in href:
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        if href.startswith('http'):
                            clean_url = href.split('?')[0]
                            article_links.add(clean_url)
                
                # Check if we've reached the bottom
                if abs(current_height - last_height) < 10:
                    no_change_count += 1
                    if no_change_count >= 2:
                        break
                else:
                    no_change_count = 0
                
                last_height = current_height
                scroll_attempts += 1
                
                if scroll_position >= current_height - 100:
                    no_change_count += 1
                    if no_change_count >= 2:
                        break
                
                # Progress update
                if scroll_attempts % 5 == 0 or scroll_attempts == 1:
                    print(f"  Found {len(article_links)} unique articles... (scroll {scroll_attempts}/{max_scrolls})")
            
            article_links_list = list(article_links)
            print(f"\n✓ Collected {len(article_links_list)} unique article links")
            
            # Save to file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(article_links_list, f, indent=2)
            
            print(f"✓ Links saved to {output_file}")
            return article_links_list
            
        except Exception as e:
            print(f"Error collecting links: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def _handle_cloudflare(self):
        """Handle Cloudflare challenge"""
        try:
            self.human_delay(2, 3)
            page_title = self.page.title()
            
            if 'Just a moment' in page_title:
                print("  ⚠ Cloudflare challenge detected, waiting...")
                
                # Try clicking checkbox
                try:
                    checkbox = self.page.query_selector('input[type="checkbox"], .cb-lb, [data-ray]')
                    if checkbox:
                        box = checkbox.bounding_box()
                        if box:
                            self.page.mouse.move(
                                box['x'] + box['width'] / 2,
                                box['y'] + box['height'] / 2,
                                steps=random.randint(5, 10)
                            )
                            self.human_delay(0.5, 1.0)
                        checkbox.click()
                        self.human_delay(3, 5)
                except:
                    pass
                
                # Wait for challenge to pass
                max_wait = 30000
                waited = 0
                while waited < max_wait:
                    try:
                        current_title = self.page.title()
                        if 'Just a moment' not in current_title:
                            print("  ✓ Cloudflare challenge passed")
                            return
                        self.human_delay(2, 3)
                        waited += 3000
                        if waited % 10000 == 0:
                            print(f"  ⏳ Still waiting... ({waited/1000:.0f}s)")
                    except:
                        break
        except:
            pass

