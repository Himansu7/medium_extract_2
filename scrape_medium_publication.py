"""
Complete Medium Publication Scraper using Playwright
Scrapes all articles from a Medium publication and exports to CSV for Webflow import
"""

import csv
import re
import time
import random
from datetime import datetime
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup, Comment
import html
try:
    from playwright_stealth import stealth_sync
    STEALTH_AVAILABLE = True
except ImportError:
    STEALTH_AVAILABLE = False
    print("Warning: playwright-stealth not available. Install it for better Cloudflare bypass.")


class MediumScraper:
    def __init__(self, headless=False):
        self.headless = headless
        self.articles_data = []
        self.article_links = []
        self.base_url = "https://medium.com"
        self.publication_name = None  # Will be extracted from URL
        
    def human_delay(self, min_seconds=1, max_seconds=3):
        """Add random delay to mimic human behavior"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        
    def clean_text(self, text):
        """Clean text for Webflow CRM compatibility"""
        if not text:
            return ""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters that might cause issues
        text = text.strip()
        return text
    
    def clean_html_content(self, html_content):
        """Clean HTML content by removing ads, buttons, and unwanted elements"""
        if not html_content:
            return ""
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove ad banners and sponsored content
        for element in soup.find_all(['div', 'section', 'aside'], 
                                     class_=re.compile(r'ad|sponsor|promo|banner|advertisement', re.I)):
            element.decompose()
        
        # Remove elements with ad-related attributes
        for element in soup.find_all(attrs={'data-ad': True, 'data-sponsor': True}):
            element.decompose()
        
        # Remove buttons (save, listen, follow, etc.) and Share buttons
        button_texts = ['save', 'listen', 'follow', 'subscribe', 'sign up', 'get started', 
                        'read more', 'continue reading', 'show more', 'show less', 'share']
        for button in soup.find_all(['button', 'a']):
            button_text = button.get_text().lower().strip()
            # Check button text
            if any(bt in button_text for bt in button_texts):
                # Check if it's a navigation/action button, not content
                if len(button_text) < 50:  # Short text = likely a button
                    button.decompose()
            # Also check for Share button by data-testid or aria-label
            try:
                data_testid = button.get('data-testid', '') or ''
                aria_label = button.get('aria-label', '') or ''
                button_class = button.get('class', []) or []
                if (data_testid.lower() in ['headersocialsharebutton', 'share'] or
                    aria_label.lower() == 'share post' or
                    'share' in str(button_class).lower()):
                    button.decompose()
            except (AttributeError, TypeError):
                pass
        
        # Remove image-related text patterns
        image_text_patterns = [
            r'click.*image|tap.*image|image.*click|open.*image',
            r'click.*to.*enlarge|tap.*to.*enlarge',
            r'image.*credit|photo.*credit',
            r'click.*here.*to.*view'
        ]
        for pattern in image_text_patterns:
            for text in soup.find_all(string=re.compile(pattern, re.I)):
                parent = text.parent
                if parent and parent.name in ['p', 'span', 'div', 'figcaption']:
                    # Only remove if it's a short text (likely caption, not content)
                    if len(text.strip()) < 100:
                        parent.decompose()
        
        # Process images - remove only author/profile images, keep article images
        for img in soup.find_all('img'):
            alt_text = (img.get('alt') or '').lower()
            src = img.get('src') or ''
            src_lower = src.lower()
            
            # Remove ONLY author photos and profile images
            # Check for author photo by data-testid, alt text, or src
            is_author_photo = (
                img.get('data-testid') == 'authorPhoto' or
                any(keyword in alt_text or keyword in src_lower for keyword in 
                   ['author', 'profile', 'avatar', 'user', 'writer']) or
                'authorPhoto' in str(img.get('class', []))
            )
            if is_author_photo:
                img.decompose()
                continue
            
            # Process article images - ensure they have proper src
            # Check for lazy-loaded images with data attributes or invalid src
            if (not src or src.startswith('data:') or 'placeholder' in src_lower or 
                'loading' in src_lower or len(src) < 10 or '1x1' in src_lower or 'blank' in src_lower):
                # Try to get src from data-src or other attributes (lazy loading)
                img_src = (img.get('data-src') or 
                          img.get('data-lazy-src') or 
                          img.get('data-original') or 
                          img.get('data-url') or
                          img.get('data-image') or
                          '')
                if img_src and not img_src.startswith('data:') and 'placeholder' not in img_src.lower() and len(img_src) > 10:
                    img['src'] = img_src
                elif img.get('srcset'):
                    # Get first src from srcset
                    srcset = img.get('srcset', '').split(',')[0].strip().split()[0]
                    if srcset and not srcset.startswith('data:') and len(srcset) > 10:
                        img['src'] = srcset
                else:
                    # Check parent figure or picture element for data attributes
                    parent = img.parent
                    if parent and parent.name in ['figure', 'picture']:
                        parent_src = (parent.get('data-src') or 
                                     parent.get('data-lazy-src') or 
                                     parent.get('data-original') or 
                                     parent.get('data-url') or
                                     '')
                        if parent_src and not parent_src.startswith('data:') and 'placeholder' not in parent_src.lower() and len(parent_src) > 10:
                            img['src'] = parent_src
                        else:
                            # Try to find src in style attribute (sometimes images are in background-image)
                            style = img.get('style', '')
                            if 'background-image' in style:
                                bg_match = re.search(r'url\(["\']?([^"\']+)["\']?\)', style)
                                if bg_match:
                                    img['src'] = bg_match.group(1)
                                else:
                                    # No valid src found - KEEP the image (src will be injected from DOM data)
                                    pass
                            else:
                                # No valid src found - KEEP the image (src will be injected from DOM data)
                                pass
                    else:
                        # Try to find src in style attribute (sometimes images are in background-image)
                        style = img.get('style', '')
                        if 'background-image' in style:
                            bg_match = re.search(r'url\(["\']?([^"\']+)["\']?\)', style)
                            if bg_match:
                                img['src'] = bg_match.group(1)
                            else:
                                # No valid src found - DON'T remove, keep the img tag without src
                                # It might be set later or be a placeholder that should be preserved
                                pass
                        else:
                            # No valid src found - DON'T remove, keep the img tag
                            # The src might be set from DOM data or be a valid placeholder
                            pass
            
            # Fix relative URLs to absolute
            current_src = img.get('src', '')
            if current_src.startswith('//'):
                img['src'] = 'https:' + current_src
            elif current_src.startswith('/') and not current_src.startswith('//'):
                img['src'] = f"https://medium.com{current_src}"
            
            # Ensure alt text exists
            if not img.get('alt'):
                img['alt'] = alt_text or 'Article image'
            
            # Add styling for Webflow
            img['style'] = 'max-width: 100%; height: auto; display: block; margin: 20px 0;'
            
            # Remove srcset and sizes attributes (keep only src for simplicity)
            if img.get('srcset'):
                del img['srcset']
            if img.get('sizes'):
                del img['sizes']
        
        # Remove social sharing buttons and widgets
        for element in soup.find_all(['div', 'section'], 
                                    class_=re.compile(r'share|social|twitter|facebook|linkedin', re.I)):
            element.decompose()
        
        # Remove newsletter signup forms and Medium follow prompts
        for element in soup.find_all(['form', 'div'], 
                                    class_=re.compile(r'newsletter|signup|subscribe', re.I)):
            element.decompose()
        
        # Remove Medium-specific follow prompts like "Get [author]'s stories in your inbox"
        follow_prompt_patterns = [
            r'get.*stories.*inbox',
            r'join medium.*free',
            r'get updates.*writer',
            r'join medium.*updates'
        ]
        for pattern in follow_prompt_patterns:
            for text in soup.find_all(string=re.compile(pattern, re.I)):
                parent = text.parent
                if parent and hasattr(parent, 'name'):
                    # Remove the entire container
                    container = parent
                    while container and hasattr(container, 'name') and container.name not in ['article', 'main', 'body']:
                        if container.name in ['div', 'section', 'aside', 'p']:
                            container.decompose()
                            break
                        container = getattr(container, 'parent', None)
                    if container and hasattr(container, 'name') and container.name in ['div', 'section', 'aside', 'p']:
                        container.decompose()
        
        # Also remove by text content in divs/sections
        for element in soup.find_all(['div', 'section', 'p']):
            text = element.get_text().lower().strip()
            if any(phrase in text for phrase in [
                'get technogise\'s stories in your inbox',
                'join medium for free',
                'get updates from this writer',
                'follow on medium'
            ]) and len(text) < 200:
                element.decompose()
        
        # Remove empty paragraphs and divs (but NOT figure elements that might contain images or videos)
        for element in soup.find_all(['p', 'div', 'span']):
            # Don't remove if it contains an img tag or iframe (video)
            if element.find('img') or element.find('iframe'):
                continue
            text = element.get_text(strip=True)
            if not text or len(text) < 3:
                element.decompose()
        
        # Remove script, style, and noscript tags
        for script in soup(['script', 'style', 'noscript']):
            script.decompose()
        
        # Preserve YouTube/video iframes but remove other iframes
        iframe_count_before = len(soup.find_all('iframe'))
        for iframe in soup.find_all('iframe'):
            # Check src attribute, and also data-src for lazy-loaded iframes
            src = iframe.get('src') or ''
            data_src = iframe.get('data-src') or ''
            src_lower = (src or data_src or '').lower()
            
            # Keep YouTube, Vimeo, and other video embeds
            # Check for video domains directly or in URL-encoded form (e.g., Embedly widgets)
            is_video_embed = False
            if src_lower:
                # Check for direct video domains
                if any(domain in src_lower for domain in ['youtube.com', 'youtu.be', 'vimeo.com', 'dailymotion.com', 'player.vimeo.com']):
                    is_video_embed = True
                # Check for URL-encoded video domains (e.g., Embedly: youtube.com%2Fembed)
                elif any(encoded in src_lower for encoded in ['youtube.com', 'youtu.be', 'vimeo.com', 'dailymotion.com']):
                    is_video_embed = True
                # Check for embedly.com with youtube/vimeo in the URL
                elif 'embedly.com' in src_lower and any(video in src_lower for video in ['youtube', 'youtu', 'vimeo', 'dailymotion']):
                    is_video_embed = True
            
            if is_video_embed:
                # If iframe has data-src but no src, copy it
                if not src and data_src:
                    iframe['src'] = data_src
                    src = data_src
                
                # Convert Embedly URLs to direct YouTube/Vimeo embed URLs for Webflow compatibility
                import urllib.parse
                current_src = iframe.get('src', '')
                
                # Handle Embedly YouTube URLs
                if 'embedly.com' in current_src.lower() and 'youtube' in current_src.lower():
                    try:
                        # Extract YouTube video ID from Embedly URL
                        parsed = urllib.parse.urlparse(current_src)
                        params = urllib.parse.parse_qs(parsed.query)
                        
                        # Try to get YouTube URL from src parameter
                        if 'src' in params:
                            src_param = urllib.parse.unquote(params['src'][0])
                            # Extract video ID from youtube.com/embed/VIDEO_ID or youtube.com/watch?v=VIDEO_ID
                            match = re.search(r'youtube\.com/embed/([a-zA-Z0-9_-]+)', src_param)
                            if match:
                                video_id = match.group(1)
                                # Convert to YouTube embed URL (required for iframes)
                                iframe['src'] = f'https://www.youtube.com/embed/{video_id}'
                            # Try youtube.com/watch?v= format
                            elif 'youtube.com/watch' in src_param:
                                match = re.search(r'youtube\.com/watch\?v=([a-zA-Z0-9_-]+)', src_param)
                                if match:
                                    video_id = match.group(1)
                                    # Convert to embed format for iframe
                                    iframe['src'] = f'https://www.youtube.com/embed/{video_id}'
                            # Or try to extract from youtu.be
                            elif 'youtu.be' in src_param:
                                match = re.search(r'youtu\.be/([a-zA-Z0-9_-]+)', src_param)
                                if match:
                                    video_id = match.group(1)
                                    iframe['src'] = f'https://www.youtube.com/embed/{video_id}'
                    except Exception:
                        # If conversion fails, keep original URL
                        pass
                
                # Handle youtu.be short URLs - convert to embed format
                elif 'youtu.be' in current_src.lower():
                    try:
                        match = re.search(r'youtu\.be/([a-zA-Z0-9_-]+)', current_src)
                        if match:
                            video_id = match.group(1)
                            iframe['src'] = f'https://www.youtube.com/embed/{video_id}'
                    except Exception:
                        pass
                
                # Handle watch URLs - convert to embed format (required for iframes in Webflow)
                elif 'youtube.com/watch' in current_src.lower():
                    try:
                        match = re.search(r'youtube\.com/watch\?v=([a-zA-Z0-9_-]+)', current_src)
                        if match:
                            video_id = match.group(1)
                            iframe['src'] = f'https://www.youtube.com/embed/{video_id}'
                    except Exception:
                        pass
                
                # Ensure iframe has proper attributes for Webflow
                if not iframe.get('width'):
                    iframe['width'] = '100%'
                if not iframe.get('height'):
                    iframe['height'] = '315'
                iframe['style'] = 'max-width: 100%; height: auto; display: block; margin: 20px 0;'
                # Add allowfullscreen for better compatibility
                iframe['allowfullscreen'] = 'true'
                iframe['frameborder'] = '0'
            else:
                # Remove non-video iframes (ads, etc.)
                iframe.decompose()
        
        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()
        
        # Clean up links that are just buttons
        for link in soup.find_all('a'):
            link_text = link.get_text(strip=True).lower()
            if link_text in ['save', 'listen', 'follow', 'subscribe']:
                link.decompose()
        
        # Clean up the HTML
        cleaned_html = str(soup)
        
        # Convert any remaining relative image URLs to absolute
        cleaned_html = re.sub(r'src="(//[^"]+)"', r'src="https:\1"', cleaned_html)
        cleaned_html = re.sub(r'src="(/[^"]+)"', r'src="https://medium.com\1"', cleaned_html)
        
        # Remove multiple consecutive newlines and whitespace
        cleaned_html = re.sub(r'\n{3,}', '\n\n', cleaned_html)
        cleaned_html = re.sub(r'[ \t]+', ' ', cleaned_html)
        
        return cleaned_html.strip()
    
    def check_cloudflare(self, page):
        """Check if Cloudflare challenge is present and wait for it to complete"""
        try:
            # Check for Cloudflare challenge indicators
            cloudflare_indicators = [
                'Checking your browser before accessing',
                'Just a moment',
                'DDoS protection by Cloudflare',
                'cf-browser-verification',
                'cf-challenge',
                'challenge-platform'
            ]
            
            page_content = page.content()
            for indicator in cloudflare_indicators:
                if indicator.lower() in page_content.lower():
                    print("Cloudflare challenge detected, waiting...")
                    # Wait for Cloudflare to complete
                    try:
                        page.wait_for_load_state('networkidle', timeout=45000)
                        # Additional wait for JavaScript to complete
                        time.sleep(3)
                        # Check if challenge is still present
                        page_content_after = page.content()
                        if any(ind.lower() in page_content_after.lower() for ind in cloudflare_indicators):
                            print("Cloudflare challenge still present, waiting longer...")
                            time.sleep(5)
                    except:
                        pass
                    break
        except Exception as e:
            print(f"Error checking Cloudflare: {e}")
    
    def extract_publication_name(self, url):
        """Extract publication name from URL"""
        # Extract from URL like https://medium.com/technogise/all
        # or https://medium.com/@username/publication-name
        parts = url.replace('https://medium.com/', '').replace('http://medium.com/', '').split('/')
        if parts and parts[0]:
            pub_name = parts[0].replace('@', '')
            return pub_name
        return None
    
    def extract_article_links(self, page):
        """Extract all article links from the publication page by scrolling to the end"""
        print("=" * 60)
        print("STEP 1: Collecting all article links by scrolling to page end...")
        print("=" * 60)
        
        if not self.publication_name:
            current_url = page.url
            self.publication_name = self.extract_publication_name(current_url)
            print(f"Detected publication name: {self.publication_name}")
        
        article_links = set()
        scroll_attempts = 0
        max_scrolls = 200  # Increased significantly to handle large publications
        last_height = 0
        no_change_count = 0
        consecutive_no_new_links = 0
        last_link_count = 0
        stable_count = 0  # Count how many times we've been at the same height with same link count
        
        # Check for Cloudflare on initial load
        self.check_cloudflare(page)
        
        # Initial wait for page to load
        self.human_delay(2, 3)
        
        # Helper function to clean URLs
        def clean_url(href):
            """Clean URL by removing query parameters but keeping the base URL"""
            if '?' in href:
                href = href.split('?')[0]
            return href
        
        while scroll_attempts < max_scrolls:
            # Scroll gradually to trigger lazy loading
            scroll_distance = random.randint(600, 1200)
            page.evaluate(f"window.scrollBy(0, {scroll_distance})")
            
            # Shorter delay for faster scrolling - just enough for content to load
            self.human_delay(0.5, 1.0)
            
            # Get current scroll height
            current_height = page.evaluate("document.body.scrollHeight")
            scroll_position = page.evaluate("window.pageYOffset + window.innerHeight")
            
            # Find all article links with multiple strategies
            # Strategy 1: Links in article elements
            try:
                article_elements = page.query_selector_all(f'article a[href*="/{self.publication_name}/"]')
                for element in article_elements:
                    href = element.get_attribute('href')
                    if href:
                        # Clean the href
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        elif not href.startswith('http'):
                            continue
                        
                        # Remove query parameters for cleaner URLs
                        href = clean_url(href)
                        
                        # Filter out non-article links
                        if f'/{self.publication_name}/' in href and not any(exclude in href for exclude in [
                            '/tag/', '/search', '/about', '/members', '/archive', 
                            '/latest', '/top', '/followers', '/following', '/settings'
                        ]):
                            # Check if it looks like an article URL (has a slug)
                            parts = href.split('/')
                            # Exclude if it ends with just publication name or /all
                            if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                # Make sure it's not just the base publication URL
                                if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                    article_links.add(href)
            except Exception as e:
                print(f"Error extracting links (strategy 1): {e}")
            
            # Strategy 2: Post preview links
            try:
                preview_links = page.query_selector_all('[data-testid="post-preview-title"] a, h2 a, h3 a, a[data-action="open-post"]')
                for link in preview_links:
                    href = link.get_attribute('href')
                    if href and f'/{self.publication_name}/' in href:
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        if href.startswith('http'):
                            href = clean_url(href)
                            if not any(exclude in href for exclude in [
                                '/tag/', '/search', '/about', '/members', '/archive'
                            ]):
                                parts = href.split('/')
                                # Exclude if it ends with just publication name or /all
                                if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                    # Make sure it's not just the base publication URL
                                    if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                        article_links.add(href)
            except Exception as e:
                print(f"Error extracting links (strategy 2): {e}")
            
            # Strategy 3: All links containing the publication name
            try:
                all_links = page.query_selector_all(f'a[href*="/{self.publication_name}/"]')
                for link in all_links:
                    href = link.get_attribute('href')
                    if href:
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        if href.startswith('http') and f'/{self.publication_name}/' in href:
                            href = clean_url(href)
                            if not any(exclude in href for exclude in [
                                '/tag/', '/search', '/about', '/members', '/archive',
                                '/latest', '/top', '/followers', '/following', '/settings'
                            ]):
                                parts = href.split('/')
                                # Exclude if it ends with just publication name or /all
                                if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                    # Make sure it's not just the base publication URL
                                    if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                        article_links.add(href)
            except Exception as e:
                print(f"Error extracting links (strategy 3): {e}")
            
            # Check if we found new links
            current_link_count = len(article_links)
            if current_link_count == last_link_count:
                consecutive_no_new_links += 1
            else:
                consecutive_no_new_links = 0
                last_link_count = current_link_count
            
            # Check if page height and link count are stable
            height_stable = abs(current_height - last_height) < 10
            links_stable = (current_link_count == last_link_count)
            
            if height_stable and links_stable:
                stable_count += 1
            else:
                stable_count = 0
            
            # Check if we've reached the bottom - more aggressive detection
            at_bottom = scroll_position >= current_height - 50
            
            # If we're at the bottom AND height is stable, check if we're really done
            if at_bottom and height_stable:
                no_change_count += 1
                # Reduced threshold - stop faster when at bottom
                if no_change_count >= 3:
                    # Try scrolling to absolute bottom once to be sure
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    self.human_delay(1, 1.5)
                    # Re-extract links after scrolling to bottom
                    try:
                        final_elements = page.query_selector_all(f'article a[href*="/{self.publication_name}/"]')
                        for element in final_elements:
                            href = element.get_attribute('href')
                            if href:
                                if href.startswith('/'):
                                    href = f"{self.base_url}{href}"
                                if href.startswith('http'):
                                    href = clean_url(href)
                                    if f'/{self.publication_name}/' in href and not any(exclude in href for exclude in [
                                        '/tag/', '/search', '/about', '/members', '/archive'
                                    ]):
                                        parts = href.split('/')
                                        if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                            if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                                article_links.add(href)
                    except:
                        pass
                    
                    # Check one more time after scrolling to bottom
                    new_height = page.evaluate("document.body.scrollHeight")
                    new_link_count = len(article_links)
                    
                    # If height didn't change and no new links, we're done
                    if abs(new_height - current_height) < 10 and new_link_count == current_link_count:
                        print(f"Reached page end. Final count: {new_link_count} articles")
                        break
            else:
                no_change_count = 0
            
            last_height = current_height
            scroll_attempts += 1
            
            # If we're at the bottom and stable, break faster
            if at_bottom and stable_count >= 5:  # Reduced from 15 to 5
                print(f"Reached bottom and stable. Final count: {len(article_links)} articles")
                break
            
            # Break if no new links for a reasonable time (reduced from 30 to 15)
            if consecutive_no_new_links >= 15:
                print(f"No new links found for 15 consecutive scrolls. Current count: {len(article_links)}")
                # Try one final scroll to bottom before giving up
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                self.human_delay(1, 1.5)
                # Re-check links one more time
                try:
                    final_check = page.query_selector_all(f'a[href*="/{self.publication_name}/"]')
                    for link in final_check:
                        href = link.get_attribute('href')
                        if href:
                            if href.startswith('/'):
                                href = f"{self.base_url}{href}"
                            if href.startswith('http'):
                                href = clean_url(href)
                                if f'/{self.publication_name}/' in href and not any(exclude in href for exclude in [
                                    '/tag/', '/search', '/about', '/members', '/archive'
                                ]):
                                    parts = href.split('/')
                                    if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                        if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                            article_links.add(href)
                except:
                    pass
                print(f"Final link collection complete. Total: {len(article_links)} articles")
                break
            
            print(f"Found {len(article_links)} unique articles... (scroll {scroll_attempts}/{max_scrolls}, position: {int(scroll_position)}/{int(current_height)}, stable: {stable_count})")
        
        # Final quick scroll to bottom to ensure we got everything
        print("\nPerforming final quick scroll to collect any remaining links...")
        for i in range(2):  # Reduced from 5 to 2 - faster
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            self.human_delay(0.8, 1.2)  # Reduced delay
            # Quick up/down to trigger lazy loading
            page.evaluate("window.scrollBy(0, -100)")
            self.human_delay(0.5, 0.8)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            self.human_delay(0.8, 1.2)
        
        # Final comprehensive link collection with all strategies
        print("Performing final comprehensive link collection...")
        self.human_delay(1, 1.5)  # Reduced delay
        
        def collect_all_links():
            """Helper function to collect links using all strategies"""
            links_found = set()
            try:
                # Strategy 1: Article elements
                elements = page.query_selector_all(f'article a[href*="/{self.publication_name}/"]')
                for element in elements:
                    href = element.get_attribute('href')
                    if href:
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        if href.startswith('http'):
                            href = clean_url(href)
                            if f'/{self.publication_name}/' in href and not any(exclude in href for exclude in [
                                '/tag/', '/search', '/about', '/members', '/archive'
                            ]):
                                parts = href.split('/')
                                if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                    if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                        links_found.add(href)
            except:
                pass
            
            try:
                # Strategy 2: All links
                all_links = page.query_selector_all(f'a[href*="/{self.publication_name}/"]')
                for link in all_links:
                    href = link.get_attribute('href')
                    if href:
                        if href.startswith('/'):
                            href = f"{self.base_url}{href}"
                        if href.startswith('http'):
                            href = clean_url(href)
                            if f'/{self.publication_name}/' in href and not any(exclude in href for exclude in [
                                '/tag/', '/search', '/about', '/members', '/archive', '/latest', '/top'
                            ]):
                                parts = href.split('/')
                                if len(parts) >= 4 and parts[-1] and parts[-1] != self.publication_name and parts[-1] != 'all':
                                    if not (len(parts) == 4 and parts[-1] in ['all', self.publication_name]):
                                        links_found.add(href)
            except:
                pass
            
            return links_found
        
        # Collect links once after final scroll (reduced from 3 to 1 for speed)
        new_links = collect_all_links()
        article_links.update(new_links)
        
        article_links_list = list(article_links)
        print(f"\nTotal unique articles found: {len(article_links_list)}")
        print("=" * 60)
        return article_links_list
    
    def extract_article_data(self, page, article_url, retry_count=0, max_retries=3):
        """Extract data from a single article page with Cloudflare protection"""
        try:
            print(f"\nScraping: {article_url}")
            
            # Navigate to article with retry logic
            try:
                page.goto(article_url, wait_until='networkidle', timeout=60000)
            except Exception as nav_error:
                if retry_count < max_retries:
                    print(f"Navigation failed, retrying ({retry_count + 1}/{max_retries})...")
                    self.human_delay(3, 5)
                    return self.extract_article_data(page, article_url, retry_count + 1, max_retries)
                else:
                    print(f"Failed to navigate after {max_retries} retries")
                    raise nav_error
            
            # Check for Cloudflare challenge
            self.check_cloudflare(page)
            
            # Human-like delay
            self.human_delay(2, 4)
            
            # Wait for article content to load with multiple fallbacks
            try:
                page.wait_for_selector('article', timeout=10000)
            except:
                try:
                    page.wait_for_selector('main', timeout=5000)
                except:
                    pass
            
            self.human_delay(1, 2)
            
            # Scroll a bit to trigger lazy loading
            page.evaluate("window.scrollBy(0, 300)")
            self.human_delay(0.5, 1)
            
            # Extract title
            title = ""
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
                    title_elem = page.query_selector(selector)
                    if title_elem:
                        title = self.clean_text(title_elem.inner_text())
                        if title and len(title) > 5:  # Valid title
                            break
                except:
                    continue
            
            if not title:
                print(f"Warning: Could not find title for {article_url}")
                return None
            
            # Extract author name
            author = ""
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
                    author_elem = page.query_selector(selector)
                    if author_elem:
                        author_text = self.clean_text(author_elem.inner_text())
                        if author_text and len(author_text) > 0 and len(author_text) < 100:
                            author = author_text
                            break
                except:
                    continue
            
            # Extract publication date
            pub_date = ""
            date_selectors = [
                '[data-testid="storyPublishDate"]',
                '[data-testid="storyPublishDate"] time',
                'time[datetime]',
                'time',
                '[data-testid="storyPublishDate"] span'
            ]
            for selector in date_selectors:
                try:
                    date_elem = page.query_selector(selector)
                    if date_elem:
                        # Try to get datetime attribute first
                        pub_date = (date_elem.get_attribute('datetime') or 
                                   date_elem.get_attribute('title') or 
                                   date_elem.get_attribute('aria-label') or
                                   date_elem.inner_text())
                        pub_date = self.clean_text(pub_date)
                        if pub_date:
                            break
                except:
                    continue
            
            # Extract tags
            tags = []
            tag_selectors = [
                'a[href*="/tag/"]',
                '[data-testid="tag"]',
                'a[href^="/tag/"]',
                '.tags a'
            ]
            for selector in tag_selectors:
                try:
                    tag_elements = page.query_selector_all(selector)
                    for tag_elem in tag_elements:
                        tag_text = self.clean_text(tag_elem.inner_text())
                        # Filter valid tags
                        if (tag_text and tag_text not in tags and 
                            len(tag_text) < 50 and 
                            len(tag_text) > 0 and
                            tag_text.lower() not in ['tag', 'tags', 'more']):
                            tags.append(tag_text)
                except:
                    continue
            
            # Extract article content (as HTML/rich text)
            content_html = ""
            all_images_data = []  # Initialize outside try block for later use
            all_videos_data = []  # Initialize outside try block for later use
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
                    content_elem = page.query_selector(selector)
                    if content_elem:
                        # Scroll through content to trigger lazy-loaded images
                        try:
                            # Get content height and scroll through it
                            content_height = content_elem.evaluate("el => el.scrollHeight")
                            viewport_height = page.evaluate("window.innerHeight")
                            
                            # Scroll in steps to trigger image loading
                            scroll_steps = max(3, int(content_height / (viewport_height * 0.8)))
                            for step in range(scroll_steps):
                                scroll_pos = step * (content_height / scroll_steps)
                                page.evaluate(f"window.scrollTo(0, {scroll_pos})")
                                self.human_delay(0.3, 0.5)
                            
                            # Scroll back to top
                            page.evaluate("window.scrollTo(0, 0)")
                            self.human_delay(1, 1.5)
                            
                            # Force load all lazy images by setting src from data attributes
                            try:
                                # Use page.evaluate with a function that works on the element
                                page.evaluate("""
                                    (element) => {
                                        if (!element) return;
                                        const images = element.querySelectorAll('img');
                                        images.forEach(img => {
                                            // Try to load from various lazy-loading attributes
                                            if (img.dataset.src && (!img.src || img.src.includes('data:') || img.src.includes('placeholder'))) {
                                                img.src = img.dataset.src;
                                            }
                                            if (img.dataset.lazySrc && (!img.src || img.src.includes('data:') || img.src.includes('placeholder'))) {
                                                img.src = img.dataset.lazySrc;
                                            }
                                            if (img.dataset.original && (!img.src || img.src.includes('data:') || img.src.includes('placeholder'))) {
                                                img.src = img.dataset.original;
                                            }
                                            if (img.dataset.url && (!img.src || img.src.includes('data:') || img.src.includes('placeholder'))) {
                                                img.src = img.dataset.url;
                                            }
                                            // Handle srcset
                                            if (img.srcset && (!img.src || img.src.includes('data:') || img.src.includes('placeholder'))) {
                                                const firstSrc = img.srcset.split(',')[0].trim().split(' ')[0];
                                                if (firstSrc) img.src = firstSrc;
                                            }
                                            // Also check parent elements for image data
                                            let parent = img.parentElement;
                                            if (parent && parent.dataset && parent.dataset.src && (!img.src || img.src.includes('data:'))) {
                                                img.src = parent.dataset.src;
                                            }
                                        });
                                    }
                                """, content_elem)
                            except Exception as e:
                                print(f"Warning: Could not trigger image loading: {e}")
                            self.human_delay(1, 2)
                            
                        except Exception as e:
                            print(f"Warning: Could not trigger image loading: {e}")
                        
                        # CRITICAL: Ensure all images have proper src attributes BEFORE extracting HTML
                        try:
                            # Force all images to have src attributes set from data attributes
                        # This includes images in figure elements, picture elements, etc.
                            page.evaluate("""
                                (element) => {
                                    if (!element) return;
                                    
                                    // Get all images including those in figure, picture, etc.
                                    const images = element.querySelectorAll('img');
                                    images.forEach(img => {
                                        // If img doesn't have a valid src, try to get it from data attributes
                                        if (!img.src || img.src.includes('data:') || img.src.includes('placeholder') || img.src.length < 10) {
                                            // Try various data attributes
                                            const dataSrc = img.dataset.src || img.dataset.lazySrc || img.dataset.original || img.dataset.url || '';
                                            if (dataSrc && !dataSrc.includes('data:') && !dataSrc.includes('placeholder') && dataSrc.length > 10) {
                                                img.src = dataSrc;
                                            } else if (img.srcset) {
                                                // Get first src from srcset
                                                const firstSrc = img.srcset.split(',')[0].trim().split(' ')[0];
                                                if (firstSrc && !firstSrc.includes('data:') && firstSrc.length > 10) {
                                                    img.src = firstSrc;
                                                }
                                            }
                                        }
                                        
                                        // Also check parent figure or picture for data attributes
                                        let parent = img.parentElement;
                                        if (parent && (parent.tagName === 'FIGURE' || parent.tagName === 'PICTURE')) {
                                            const parentDataSrc = parent.dataset.src || parent.dataset.lazySrc || parent.dataset.original || '';
                                            if (parentDataSrc && (!img.src || img.src.includes('data:'))) {
                                                img.src = parentDataSrc;
                                            }
                                        }
                                        
                                        // Ensure alt text exists
                                        if (!img.alt) {
                                            img.alt = 'Article image';
                                        }
                                        
                                        // Remove loading attribute to ensure image is visible
                                        img.removeAttribute('loading');
                                    });
                                }
                            """, content_elem)
                            self.human_delay(1, 2)  # Wait longer for images to load
                        except Exception as e:
                            print(f"Warning: Could not set image src attributes: {e}")
                        
                        # CRITICAL: Extract ALL image data from DOM BEFORE getting HTML
                        # This ensures we capture images even if they don't have src in the HTML
                        all_images_data = []
                        try:
                            all_images_data = page.evaluate("""
                                (element) => {
                                    if (!element) return [];
                                    const images = element.querySelectorAll('img');
                                    const imageData = [];
                                    images.forEach((img, index) => {
                                        // Try to get src from multiple sources
                                        let src = img.src || img.dataset.src || img.dataset.lazySrc || 
                                                 img.dataset.original || img.dataset.url || '';
                                        
                                        // If src is from srcset, extract it
                                        if ((!src || src.includes('data:') || src.includes('placeholder')) && img.srcset) {
                                            const srcsetSrc = img.srcset.split(',')[0].trim().split(' ')[0];
                                            if (srcsetSrc && !srcsetSrc.includes('data:')) {
                                                src = srcsetSrc;
                                            }
                                        }
                                        
                                        // Get parent element info (figure, picture, etc.)
                                        const parent = img.parentElement;
                                        const parentTag = parent ? parent.tagName : '';
                                        
                                        // Try parent data attributes if img doesn't have src
                                        if ((!src || src.includes('data:') || src.includes('placeholder')) && parent) {
                                            const parentSrc = parent.dataset.src || parent.dataset.lazySrc || 
                                                            parent.dataset.original || parent.dataset.url || '';
                                            if (parentSrc && !parentSrc.includes('data:') && parentSrc.length > 10) {
                                                src = parentSrc;
                                            }
                                        }
                                        
                                        // Only include if we have a valid src
                                        if (src && !src.includes('data:') && !src.includes('placeholder') && src.length > 10) {
                                            imageData.push({
                                                src: src,
                                                alt: img.alt || 'Article image',
                                                index: index,
                                                parentTag: parentTag,
                                                hasSrc: !!img.src
                                            });
                                        }
                                    });
                                    return imageData;
                                }
                            """, content_elem)
                            
                        except Exception as e:
                            print(f"Warning: Could not extract image data from DOM: {e}")
                        
                        # CRITICAL: Extract YouTube/video iframes from DOM BEFORE getting HTML
                        all_videos_data = []
                        try:
                            all_videos_data = page.evaluate("""
                                (element) => {
                                    if (!element) return [];
                                    const videos = element.querySelectorAll('iframe');
                                    const videoData = [];
                                    videos.forEach((iframe, index) => {
                                        const src = iframe.src || iframe.dataset.src || '';
                                        // Check if it's a video embed (YouTube, Vimeo, etc.)
                                        if (src && (
                                            src.includes('youtube.com') || 
                                            src.includes('youtu.be') || 
                                            src.includes('vimeo.com') || 
                                            src.includes('dailymotion.com') ||
                                            src.includes('player.vimeo.com')
                                        )) {
                                            videoData.push({
                                                src: src,
                                                width: iframe.width || '100%',
                                                height: iframe.height || '315',
                                                index: index,
                                                html: iframe.outerHTML
                                            });
                                        }
                                    });
                                    return videoData;
                                }
                            """, content_elem)
                            
                            if all_videos_data and len(all_videos_data) > 0:
                                print(f"Found {len(all_videos_data)} video embeds in article DOM")
                        except Exception as e:
                            print(f"Warning: Could not extract video data from DOM: {e}")
                        
                        # Get the article HTML
                        content_html = content_elem.inner_html()
                        
                        # CRITICAL: Inject image src attributes into HTML using DOM data
                        if all_images_data and len(all_images_data) > 0:
                            try:
                                import re
                                # Count images with valid src in HTML
                                img_tags_with_src = len(re.findall(r'<img[^>]*src=["\']([^"\']+)["\']', content_html))
                                
                                if img_tags_with_src < len(all_images_data):
                                    
                                    # Parse HTML and inject image src attributes
                                    soup_temp = BeautifulSoup(content_html, 'html.parser')
                                    
                                    # Find all img tags in the HTML (including those without src)
                                    img_elements = soup_temp.find_all('img')
                                    
                                    # Match and update images
                                    img_data_index = 0
                                    for img in img_elements:
                                        current_src = img.get('src', '')
                                        
                                        # If img doesn't have valid src, try to update it
                                        if (not current_src or current_src.startswith('data:') or 
                                            'placeholder' in current_src.lower() or len(current_src) < 10):
                                            
                                            # Use the next available image data from DOM
                                            if img_data_index < len(all_images_data):
                                                img_data = all_images_data[img_data_index]
                                                if img_data['src']:
                                                    img['src'] = img_data['src']
                                                    if not img.get('alt') and img_data['alt']:
                                                        img['alt'] = img_data['alt']
                                                    # Add styling for Webflow
                                                    img['style'] = 'max-width: 100%; height: auto; display: block; margin: 20px 0;'
                                                    img_data_index += 1
                                        
                                        # If img already has src, check if it's valid
                                        elif current_src and not current_src.startswith('data:'):
                                            # Ensure it has alt and styling
                                            if not img.get('alt'):
                                                img['alt'] = 'Article image'
                                            img['style'] = 'max-width: 100%; height: auto; display: block; margin: 20px 0;'
                                    
                                    content_html = str(soup_temp)
                                    print(f"Updated HTML with {img_data_index} image src attributes")
                                    
                                    
                            except Exception as e:
                                print(f"Warning: Could not inject images into HTML: {e}")
                                import traceback
                                traceback.print_exc()
                        
                        if content_html and len(content_html) > 100:  # Valid content
                            break
                except:
                    continue
            
            if not content_html or len(content_html) < 100:
                print(f"Warning: Could not find sufficient content for {article_url}")
                return None
            
            # CRITICAL: Inject image src from DOM data BEFORE cleaning
            # This ensures images have src attributes before the cleaning function processes them
            if all_images_data and len(all_images_data) > 0:
                try:
                    import re
                    soup_pre_clean = BeautifulSoup(content_html, 'html.parser')
                    img_elements_pre = soup_pre_clean.find_all('img')
                    
                    # Match images in HTML with DOM data and inject src
                    img_data_idx = 0
                    for img in img_elements_pre:
                        current_src = img.get('src', '')
                        # If img doesn't have valid src, inject from DOM data
                        if (not current_src or current_src.startswith('data:') or 
                            'placeholder' in current_src.lower() or len(current_src) < 10):
                            if img_data_idx < len(all_images_data):
                                img_data = all_images_data[img_data_idx]
                                if img_data['src']:
                                    img['src'] = img_data['src']
                                    if not img.get('alt'):
                                        img['alt'] = img_data['alt']
                                    img_data_idx += 1
                    
                    content_html = str(soup_pre_clean)
                except Exception as e:
                    print(f"Warning: Could not inject images before cleaning: {e}")
            
            # CRITICAL: Inject video iframes from DOM data BEFORE cleaning
            if all_videos_data and len(all_videos_data) > 0:
                try:
                    import re
                    print(f"Attempting to inject {len(all_videos_data)} video(s) into HTML...")
                    soup_video_pre = BeautifulSoup(content_html, 'html.parser')
                    iframe_elements_pre = soup_video_pre.find_all('iframe')
                    
                    # Check if videos are already in HTML
                    video_count_in_html = len([iframe for iframe in iframe_elements_pre 
                                             if any(domain in (iframe.get('src', '') or '').lower() 
                                                   for domain in ['youtube.com', 'youtu.be', 'vimeo.com', 'dailymotion.com'])])
                    
                    print(f"Found {video_count_in_html} video iframes in HTML, {len(all_videos_data)} in DOM")
                    
                    if video_count_in_html < len(all_videos_data):
                        # Need to inject videos - find empty iframes or create new ones
                        video_data_idx = 0
                        for iframe in iframe_elements_pre:
                            current_src = (iframe.get('src') or '').lower()
                            if not current_src or not any(domain in current_src for domain in ['youtube.com', 'youtu.be', 'vimeo.com', 'dailymotion.com']):
                                if video_data_idx < len(all_videos_data):
                                    video_data = all_videos_data[video_data_idx]
                                    iframe['src'] = video_data['src']
                                    if not iframe.get('width'):
                                        iframe['width'] = video_data.get('width', '100%')
                                    if not iframe.get('height'):
                                        iframe['height'] = video_data.get('height', '315')
                                    iframe['style'] = 'max-width: 100%; height: auto; display: block; margin: 20px 0;'
                                    iframe['allowfullscreen'] = 'true'
                                    video_data_idx += 1
                        
                        # If we still have videos to inject and no more empty iframes, create new ones
                        if video_data_idx < len(all_videos_data):
                            # Find a good place to insert videos (after first paragraph or image)
                            insert_point = None
                            for elem in soup_video_pre.find_all(['p', 'figure', 'div']):
                                if elem.find('img') or (elem.name == 'p' and elem.get_text(strip=True)):
                                    insert_point = elem
                                    break
                            
                            # Create new iframes for remaining videos
                            for i in range(video_data_idx, len(all_videos_data)):
                                video_data = all_videos_data[i]
                                new_iframe = soup_video_pre.new_tag('iframe')
                                new_iframe['src'] = video_data['src']
                                new_iframe['width'] = video_data.get('width', '100%')
                                new_iframe['height'] = video_data.get('height', '315')
                                new_iframe['style'] = 'max-width: 100%; height: auto; display: block; margin: 20px 0;'
                                new_iframe['allowfullscreen'] = 'true'
                                new_iframe['frameborder'] = '0'
                                
                                # Wrap in a div for better structure
                                wrapper_div = soup_video_pre.new_tag('div')
                                wrapper_div['style'] = 'margin: 20px 0;'
                                wrapper_div.append(new_iframe)
                                
                                if insert_point:
                                    insert_point.insert_after(wrapper_div)
                                    insert_point = wrapper_div
                                else:
                                    # Append to body or first div
                                    body = soup_video_pre.find('div') or soup_video_pre
                                    body.append(wrapper_div)
                        
                        content_html = str(soup_video_pre)
                        print(f"Injected {video_data_idx} video iframes before cleaning")
                        # Verify videos are now in HTML
                        soup_check = BeautifulSoup(content_html, 'html.parser')
                        final_video_count = len([iframe for iframe in soup_check.find_all('iframe') 
                                                 if any(domain in (iframe.get('src', '') or '').lower() 
                                                       for domain in ['youtube.com', 'youtu.be', 'vimeo.com', 'dailymotion.com'])])
                        print(f"Final video count in HTML: {final_video_count}")
                except Exception as e:
                    print(f"Warning: Could not inject videos before cleaning: {e}")
                    import traceback
                    traceback.print_exc()
            
            # Debug: Check for videos before cleaning
            import re
            video_count_before_clean = len(re.findall(r'<iframe[^>]*(?:youtube|youtu\.be|vimeo|dailymotion)', content_html, re.I))
            if video_count_before_clean > 0:
                print(f"Found {video_count_before_clean} video iframes in HTML before cleaning")
            
            # Clean the content
            content_html = self.clean_html_content(content_html)
            
            # Debug: Check for videos after cleaning
            video_count_after_clean = len(re.findall(r'<iframe[^>]*(?:youtube|youtu\.be|vimeo|dailymotion)', content_html, re.I))
            if video_count_after_clean != video_count_before_clean:
                print(f"Video count after cleaning: {video_count_after_clean} (was {video_count_before_clean})")
            
            if not content_html or len(content_html) < 50:
                print(f"Warning: Content too short after cleaning for {article_url}")
                return None
            
            # Join tags with comma
            tags_str = ", ".join(tags[:10])  # Limit to 10 tags
            
            
            article_data = {
                'title': title,
                'content': content_html,
                'author': author,
                'publication_date': pub_date,
                'tags': tags_str,
                'url': article_url
            }
            
            print(f"Extracted: {title[:50]}...")
            return article_data
            
        except Exception as e:
            print(f"Error scraping {article_url}: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def scrape_publication(self, publication_url):
        """Main scraping function - First collects all links, then scrapes each article"""
        with sync_playwright() as p:
            # Launch browser with stealth settings
            browser = p.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process'
                ]
            )
            
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='en-US',
                timezone_id='America/New_York',
                permissions=['geolocation'],
                extra_http_headers={
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                }
            )
            
            page = context.new_page()
            
            # Apply stealth if available
            if STEALTH_AVAILABLE:
                try:
                    stealth_sync(page)
                    print("Stealth mode enabled")
                except Exception as e:
                    print(f"Warning: Could not enable stealth mode: {e}")
            
            try:
                # STEP 1: Navigate to publication page and collect ALL links
                print(f"\nNavigating to: {publication_url}")
                page.goto(publication_url, wait_until='networkidle', timeout=60000)
                self.human_delay(3, 5)
                
                # Check for Cloudflare on initial load
                self.check_cloudflare(page)
                
                # Extract all article links by scrolling to the end
                self.article_links = self.extract_article_links(page)
                
                if not self.article_links:
                    print("No articles found!")
                    return
                
                print(f"\nCollected {len(self.article_links)} article links")
                print(f"\nLinks preview (first 5):")
                for i, link in enumerate(self.article_links[:5], 1):
                    print(f"  {i}. {link}")
                if len(self.article_links) > 5:
                    print(f"  ... and {len(self.article_links) - 5} more")
                
                # STEP 2: Navigate to each link and scrape
                print("\n" + "=" * 60)
                print(f"STEP 2: Scraping {len(self.article_links)} articles one by one...")
                print("=" * 60)
                
                for i, article_url in enumerate(self.article_links, 1):
                    print(f"\n[{i}/{len(self.article_links)}] Processing article...")
                    article_data = self.extract_article_data(page, article_url)
                    
                    if article_data:
                        self.articles_data.append(article_data)
                        print(f"Successfully scraped article {i}/{len(self.article_links)}")
                    else:
                        print(f"Failed to scrape article {i}/{len(self.article_links)}")
                    
                    # Longer delay between articles to avoid rate limiting
                    if i < len(self.article_links):
                        delay = random.uniform(3, 7)
                        print(f"Waiting {delay:.1f}s before next article...")
                        time.sleep(delay)
                
                print(f"\nSuccessfully scraped {len(self.articles_data)} out of {len(self.article_links)} articles")
                
            except Exception as e:
                print(f"Error during scraping: {str(e)}")
                import traceback
                traceback.print_exc()
            finally:
                browser.close()
    
    def export_to_csv(self, filename='medium_articles.csv'):
        """Export scraped data to CSV file"""
        if not self.articles_data:
            print("No data to export!")
            return
        
        # Remove duplicates based on URL to ensure we don't have duplicate articles
        seen_urls = set()
        unique_articles = []
        for article in self.articles_data:
            url = article.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_articles.append(article)
        
        print(f"\nExporting {len(unique_articles)} unique articles to {filename}...")
        if len(unique_articles) < len(self.articles_data):
            print(f"Removed {len(self.articles_data) - len(unique_articles)} duplicate articles")
        
        # Define CSV columns for Webflow CRM
        fieldnames = ['blog title', 'blog content as rich text', 'author name as plaintext', 'publication date', 'tags']
        
        # Use 'w' mode to overwrite, not append
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for article in unique_articles:
                writer.writerow({
                    'blog title': article['title'],
                    'blog content as rich text': article['content'],
                    'author name as plaintext': article['author'],
                    'publication date': article['publication_date'],
                    'tags': article['tags']
                })
        
        print(f"Data exported successfully to {filename}")


def main():
    """Main execution function"""
    publication_url = "https://medium.com/technogise/all"
    
    print("=" * 60)
    print("Medium Publication Scraper")
    print("=" * 60)
    
    scraper = MediumScraper(headless=False)
    scraper.scrape_publication(publication_url)
    scraper.export_to_csv('medium_articles.csv')
    
    print("\n" + "=" * 60)
    print("Scraping completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()

