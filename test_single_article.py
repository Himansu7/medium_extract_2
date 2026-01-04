"""
Test script to scrape a single article for testing
"""

from scrape_medium_publication import MediumScraper
import csv

# Article to test
TEST_ARTICLE_URL = "https://medium.com/technogise/technogiser-profiles-piyuri-sahu-6576713d84cf"
TEST_ARTICLE_TITLE = "Technogiser Profiles: Piyuri Sahu"

if __name__ == "__main__":
    print(f"Testing article: {TEST_ARTICLE_TITLE}")
    print(f"URL: {TEST_ARTICLE_URL}\n")
    
    scraper = MediumScraper(headless=False)
    
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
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
        
        try:
            # Import stealth if available
            try:
                from playwright_stealth import stealth_sync
                stealth_sync(page)
                print("Stealth mode enabled")
            except ImportError:
                print("Stealth mode not available")
            
            # Scrape the article
            print(f"\nScraping: {TEST_ARTICLE_URL}")
            article_data = scraper.extract_article_data(page, TEST_ARTICLE_URL)
            
            if article_data:
                print(f"\nSuccessfully scraped article!")
                print(f"Title: {article_data['title']}")
                print(f"Author: {article_data['author']}")
                print(f"Date: {article_data['publication_date']}")
                print(f"Tags: {article_data['tags']}")
                
                # Check for images and videos in content
                content = article_data['content']
                import re
                img_count = len(re.findall(r'<img[^>]*src=["\']([^"\']+)["\']', content))
                print(f"\nImages found in HTML: {img_count}")
                
                video_count = len(re.findall(r'<iframe[^>]*>', content, re.I))
                print(f"Videos found in HTML: {video_count}")
                if video_count > 0:
                    video_iframes = re.findall(r'<iframe[^>]*(?:youtube|youtu\.be|vimeo|dailymotion|embedly)[^>]*>', content, re.I)
                    print(f"  - {len(video_iframes)} are video embeds")
                
                # Check content before export
                content_before_export = article_data['content']
                video_in_content = len(re.findall(r'<iframe[^>]*>', content_before_export, re.I))
                print(f"Videos in article_data['content'] before CSV export: {video_in_content}")
                
                # Export to CSV
                with open('test_single_article.csv', 'w', newline='', encoding='utf-8') as csvfile:
                    fieldnames = ['blog title', 'blog content as rich text', 'author name as plaintext', 'publication date', 'tags']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerow({
                        'blog title': article_data['title'],
                        'blog content as rich text': article_data['content'],
                        'author name as plaintext': article_data['author'],
                        'publication date': article_data['publication_date'],
                        'tags': article_data['tags']
                    })
                
                # Verify after export
                with open('test_single_article.csv', 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    row = next(reader)
                    exported_content = row['blog content as rich text']
                    video_in_exported = len(re.findall(r'<iframe[^>]*>', exported_content, re.I))
                    print(f"Videos in exported CSV: {video_in_exported}")
                
                print(f"\nExported to test_single_article.csv")
                
                # Show a sample of the content HTML to check for images
                if '<img' in content:
                    print("\nImages found in content HTML!")
                    # Show first image tag
                    img_match = re.search(r'<img[^>]*>', content)
                    if img_match:
                        print(f"Sample image tag: {img_match.group(0)[:200]}...")
                else:
                    print("\nNO IMAGES found in content HTML!")
                    print("This is the issue - images are not being included in the HTML")
            else:
                print("\nFailed to scrape article")
                
        except Exception as e:
            print(f"Error: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            browser.close()

