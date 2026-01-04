"""
Content cleaning utilities for Medium articles
Removes ads, buttons, and unwanted elements for Webflow compatibility
"""

import re
from bs4 import BeautifulSoup, Comment


class ContentCleaner:
    """Cleans HTML content by removing unwanted elements"""
    
    @staticmethod
    def clean_text(text):
        """Clean plain text for Webflow CRM compatibility"""
        if not text:
            return ""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text
    
    @staticmethod
    def clean_html_content(html_content):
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
        
        # Remove buttons (save, listen, follow, etc.)
        button_texts = ['save', 'listen', 'follow', 'subscribe', 'sign up', 'get started', 
                        'read more', 'continue reading', 'show more', 'show less']
        for button in soup.find_all(['button', 'a']):
            button_text = button.get_text().lower()
            if any(bt in button_text for bt in button_texts):
                # Check if it's a navigation/action button, not content
                if len(button_text) < 50:  # Short text = likely a button
                    button.decompose()
        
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
        
        # Remove author photos and profile images
        for img in soup.find_all('img'):
            alt_text = (img.get('alt') or '').lower()
            src = (img.get('src') or '').lower()
            if any(keyword in alt_text or keyword in src for keyword in 
                   ['author', 'profile', 'avatar', 'user', 'writer']):
                img.decompose()
        
        # Remove social sharing buttons and widgets
        for element in soup.find_all(['div', 'section'], 
                                    class_=re.compile(r'share|social|twitter|facebook|linkedin', re.I)):
            element.decompose()
        
        # Remove newsletter signup forms
        for element in soup.find_all(['form', 'div'], 
                                    class_=re.compile(r'newsletter|signup|subscribe', re.I)):
            element.decompose()
        
        # Remove empty paragraphs and divs
        for element in soup.find_all(['p', 'div', 'span']):
            text = element.get_text(strip=True)
            if not text or len(text) < 3:
                element.decompose()
        
        # Remove script, style, and noscript tags
        for script in soup(['script', 'style', 'noscript', 'iframe']):
            script.decompose()
        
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
        
        # Remove multiple consecutive newlines and whitespace
        cleaned_html = re.sub(r'\n{3,}', '\n\n', cleaned_html)
        cleaned_html = re.sub(r'[ \t]+', ' ', cleaned_html)
        
        return cleaned_html.strip()

