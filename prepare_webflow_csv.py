"""
Prepare CSV for Webflow import
Reads medium_articles.csv and creates a cleaned version for Webflow
"""

import csv
import re
from bs4 import BeautifulSoup, Comment

def clean_html_for_webflow(html_content):
    """Clean HTML content specifically for Webflow import"""
    if not html_content:
        return ""
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Remove script, style, and noscript tags
    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()
    
    # Preserve YouTube/video iframes but remove other iframes
    for iframe in soup.find_all('iframe'):
        src = iframe.get('src', '').lower()
        # Check for video embeds (including Embedly)
        is_video = False
        if src:
            # Check for direct video domains
            if any(domain in src for domain in ['youtube.com', 'youtu.be', 'vimeo.com', 'dailymotion.com', 'player.vimeo.com']):
                is_video = True
            # Check for Embedly with video content
            elif 'embedly.com' in src and any(video in src for video in ['youtube', 'youtu', 'vimeo', 'dailymotion']):
                is_video = True
        
        if is_video:
            current_src = iframe.get('src', '')
            
            # Convert Embedly URLs to direct YouTube/Vimeo embed URLs for Webflow compatibility
            import urllib.parse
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
    
    # Remove buttons and interactive elements
    button_texts = ['save', 'listen', 'follow', 'subscribe', 'sign up', 'get started', 
                    'read more', 'continue reading', 'show more', 'show less', 'clap',
                    'respond', 'bookmark', 'share']
    
    for button in soup.find_all(['button', 'a']):
        button_text = button.get_text().lower().strip()
        if any(bt in button_text for bt in button_texts):
            if len(button_text) < 50:  # Short text = likely a button
                button.decompose()
    
    # Remove ad banners and sponsored content
    for element in soup.find_all(['div', 'section', 'aside'], 
                                 class_=re.compile(r'ad|sponsor|promo|banner|advertisement|medium|follow', re.I)):
        element.decompose()
    
    # Remove elements with ad-related attributes
    for element in soup.find_all(attrs={'data-ad': True, 'data-sponsor': True, 'data-action': True}):
        if 'follow' in str(element.get('data-action', '')).lower():
            element.decompose()
    
    # Remove social sharing buttons and widgets
    for element in soup.find_all(['div', 'section', 'button'], 
                                class_=re.compile(r'share|social|twitter|facebook|linkedin|medium', re.I)):
        element.decompose()
    
    # Remove Share buttons specifically by text, aria-label, or data-testid
    for button in soup.find_all('button'):
        try:
            button_text = button.get_text().lower().strip() if button else ''
            aria_label = (button.get('aria-label') or '').lower() if button else ''
            data_testid = (button.get('data-testid') or '').lower() if button else ''
            if ('share' in button_text or 'share' in aria_label or 'share' in data_testid) and len(button_text) < 20:
                button.decompose()
        except (AttributeError, TypeError):
            continue
    
    # Remove newsletter signup forms
    for element in soup.find_all(['form', 'div'], 
                                class_=re.compile(r'newsletter|signup|subscribe|follow', re.I)):
        element.decompose()
    
    # Remove Medium-specific follow prompts and newsletter banners
    # Patterns like "Get [author]'s stories in your inbox" and "Join Medium for free"
    follow_patterns = [
        r"get.*stories.*inbox",
        r"join.*medium.*free",
        r"get.*updates.*writer",
        r"follow.*medium",
        r"subscribe.*medium",
        r"get.*email.*updates",
        r"sign.*up.*medium"
    ]
    
    for pattern in follow_patterns:
        # Find elements containing these patterns
        for element in soup.find_all(['div', 'section', 'p', 'span', 'a']):
            text = element.get_text().lower()
            if re.search(pattern, text, re.I):
                # Check if it's a short promotional text (likely an ad banner)
                if len(text.strip()) < 200:  # These prompts are usually short
                    element.decompose()
    
    # Remove elements with specific Medium follow-related text
    for element in soup.find_all(['div', 'section', 'p', 'span']):
        text = element.get_text().strip().lower()
        if any(phrase in text for phrase in [
            "get", "stories", "inbox",
            "join medium for free",
            "get updates from this writer",
            "follow on medium",
            "subscribe to get",
            "sign up for medium"
        ]):
            # Check if it's a promotional banner (short text with these keywords)
            if len(text) < 200 and any(keyword in text for keyword in ['medium', 'inbox', 'subscribe', 'follow', 'join']):
                element.decompose()
    
    # Fix images for Webflow - ensure they have proper src attributes and are not author/profile images
    for img in soup.find_all('img'):
        alt_text = (img.get('alt') or '').lower()
        src = img.get('src') or ''
        src_lower = src.lower()
        
        # Remove author photos and profile images
        if any(keyword in alt_text or keyword in src_lower for keyword in 
               ['author', 'profile', 'avatar', 'user', 'writer', 'medium']):
            img.decompose()
            continue
        
        # Ensure image has a valid src
        if not src or src == '':
            img.decompose()
            continue
        
        # Fix relative URLs to absolute if needed
        if src.startswith('//'):
            img['src'] = 'https:' + src
        elif src.startswith('/'):
            # Keep relative URLs as they might be handled by Webflow
            pass
        
        # Add proper attributes for Webflow
        if not img.get('alt'):
            img['alt'] = alt_text or 'Image'
        
        # Ensure images are properly formatted for Webflow
        img['style'] = 'max-width: 100%; height: auto; display: block;'
    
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
                if len(text.strip()) < 100:
                    parent.decompose()
    
    # Remove empty paragraphs and divs
    for element in soup.find_all(['p', 'div', 'span']):
        text = element.get_text(strip=True)
        if not text or len(text) < 3:
            element.decompose()
    
    # Clean up links that are just buttons
    for link in soup.find_all('a'):
        link_text = link.get_text(strip=True).lower()
        href = link.get('href', '').lower()
        # Remove Medium-specific links
        if 'medium.com' in href and any(x in href for x in ['/follow', '/subscribe', '/save', '/listen']):
            link.decompose()
        elif link_text in ['save', 'listen', 'follow', 'subscribe', 'clap', 'respond']:
            link.decompose()
    
    # Remove any remaining Medium-specific elements
    for element in soup.find_all(attrs={'data-testid': True}):
        testid = element.get('data-testid', '').lower()
        if any(x in testid for x in ['button', 'follow', 'save', 'subscribe', 'share']):
            element.decompose()
    
    # Clean up the HTML
    cleaned_html = str(soup)
    
    # Remove multiple consecutive newlines and whitespace
    cleaned_html = re.sub(r'\n{3,}', '\n\n', cleaned_html)
    cleaned_html = re.sub(r'[ \t]+', ' ', cleaned_html)
    
    # Format code blocks - First, find elements with the specific Medium code block class
    code_block_class = 'ro qf iz rl b bh rp rq m rr rs'
    
    # Find all elements that have this class (check both list and string formats)
    code_elements = []
    for elem in soup.find_all(True):
        elem_class = elem.get('class', [])
        if elem_class:
            # Convert to string for comparison
            class_str = ' '.join(elem_class) if isinstance(elem_class, list) else str(elem_class)
            if code_block_class in class_str:
                code_elements.append(elem)
    
    for code_elem in code_elements:
        # Get the text content (preserve formatting)
        code_text = code_elem.get_text()
        
        # Create a new pre/code block with proper styling
        new_pre = soup.new_tag('pre')
        new_code = soup.new_tag('code')
        new_code.string = code_text
        new_pre.append(new_code)
        
        # Apply lighter styling for code blocks (reduced font size, no bold)
        new_pre['style'] = 'background-color: #f5f5f5; padding: 12px; border-radius: 4px; overflow-x: auto; font-family: "Courier New", Courier, monospace; font-size: 13px; line-height: 1.6; white-space: pre-wrap; word-wrap: break-word; border: 1px solid #e0e0e0; font-weight: normal;'
        new_code['style'] = 'font-family: "Courier New", Courier, monospace; font-size: 13px; font-weight: normal; color: #333;'
        
        # Replace the original element with the formatted code block
        code_elem.replace_with(new_pre)
    
    # Also format existing <pre> and <code> elements
    existing_code_elements = soup.find_all(['pre', 'code'])
    for code_elem in existing_code_elements:
        if code_elem.name == 'pre':
            # Style pre blocks with lighter styling
            code_elem['style'] = 'background-color: #f5f5f5; padding: 12px; border-radius: 4px; overflow-x: auto; font-family: "Courier New", Courier, monospace; font-size: 13px; line-height: 1.6; white-space: pre-wrap; word-wrap: break-word; border: 1px solid #e0e0e0; font-weight: normal;'
            # Ensure code inside pre is also styled
            if code_elem.find('code'):
                code_elem.find('code')['style'] = 'font-family: "Courier New", Courier, monospace; font-size: 13px; font-weight: normal; color: #333;'
        elif code_elem.name == 'code':
            # Style inline code
            if code_elem.parent and code_elem.parent.name != 'pre':
                code_elem['style'] = 'background-color: #f5f5f5; padding: 2px 6px; border-radius: 3px; font-family: "Courier New", Courier, monospace; font-size: 12px; font-weight: normal;'
            else:
                # Code inside pre - style the code element
                code_elem['style'] = 'font-family: "Courier New", Courier, monospace; font-size: 13px; font-weight: normal; color: #333;'
    
    # Remove ALL class attributes from all elements
    for element in soup.find_all(True):  # True means all tags
        if element.get('class'):
            del element['class']
    
    # Remove any remaining class attributes via regex (as backup)
    cleaned_html = str(soup)
    cleaned_html = re.sub(r'\s*class="[^"]*"', '', cleaned_html)
    cleaned_html = re.sub(r'\s*class=\'[^\']*\'', '', cleaned_html)
    
    # Ensure proper HTML structure
    cleaned_html = cleaned_html.strip()
    
    return cleaned_html

def clean_text(text):
    """Clean plain text fields"""
    if not text:
        return ""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    return text

def process_csv(input_file, output_file):
    """Process CSV file and create Webflow-ready version"""
    print(f"Reading {input_file}...")
    
    articles = []
    with open(input_file, 'r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            articles.append(row)
    
    print(f"Found {len(articles)} articles. Cleaning for Webflow...")
    
    # Clean each article
    cleaned_articles = []
    for i, article in enumerate(articles, 1):
        print(f"Cleaning article {i}/{len(articles)}: {article.get('blog title', 'Unknown')[:50]}...")
        
        # Clean title
        title = clean_text(article.get('blog title', ''))
        
        # Clean content HTML
        content = clean_html_for_webflow(article.get('blog content as rich text', ''))
        
        # Clean author
        author = clean_text(article.get('author name as plaintext', ''))
        
        # Clean publication date
        pub_date = clean_text(article.get('publication date', ''))
        
        # Clean tags
        tags = clean_text(article.get('tags', ''))
        
        cleaned_articles.append({
            'blog title': title,
            'blog content as rich text': content,
            'author name as plaintext': author,
            'publication date': pub_date,
            'tags': tags
        })
    
    # Write cleaned CSV
    print(f"\nWriting cleaned data to {output_file}...")
    fieldnames = ['blog title', 'blog content as rich text', 'author name as plaintext', 'publication date', 'tags']
    
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for article in cleaned_articles:
            writer.writerow(article)
    
    print(f"✓ Successfully created {output_file} with {len(cleaned_articles)} cleaned articles")
    print("=" * 60)
    print("Webflow-ready CSV created!")
    print("=" * 60)

if __name__ == "__main__":
    process_csv('medium_articles.csv', 'medium_articles_webflowReady.csv')

