"""
Main entry point for Medium Publication Scraper
Two-phase approach: Collect links first, then scrape
"""

import json
import os
from playwright.sync_api import sync_playwright
from link_collector import LinkCollector
from medium_scraper import MediumScraper
from csv_exporter import CSVExporter
import config


def main():
    """Main execution function"""
    print("=" * 60)
    print("Medium Publication Scraper")
    print("=" * 60)
    
    with sync_playwright() as p:
        # Launch browser with stealth settings
        browser = p.chromium.launch(
            headless=config.HEADLESS,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
            ]
        )
        
        # Create context with comprehensive stealth settings
        context = browser.new_context(
            viewport={'width': config.VIEWPORT_WIDTH, 'height': config.VIEWPORT_HEIGHT},
            user_agent=config.USER_AGENT,
            locale='en-US',
            timezone_id='America/New_York',
            permissions=['geolocation'],
            color_scheme='light',
            device_scale_factor=1,
            has_touch=False,
            is_mobile=False,
            java_script_enabled=True,
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
            }
        )
        
        # Add comprehensive stealth scripts to avoid detection
        context.add_init_script("""
            // Remove webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Add chrome object
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Override plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Override languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // Override getBattery
            if (navigator.getBattery) {
                navigator.getBattery = undefined;
            }
            
            // Override webdriver in window
            Object.defineProperty(window, 'navigator', {
                value: new Proxy(navigator, {
                    has: (target, key) => (key === 'webdriver' ? false : key in target),
                    get: (target, key) => (key === 'webdriver' ? undefined : target[key])
                })
            });
            
            // Override toString
            window.navigator.webdriver = undefined;
            
            // Add missing properties
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: () => 8
            });
            
            Object.defineProperty(navigator, 'deviceMemory', {
                get: () => 8
            });
            
            // Override canvas fingerprinting
            const getImageData = CanvasRenderingContext2D.prototype.getImageData;
            CanvasRenderingContext2D.prototype.getImageData = function() {
                const imageData = getImageData.apply(this, arguments);
                for (let i = 0; i < imageData.data.length; i += 4) {
                    imageData.data[i] += Math.floor(Math.random() * 10) - 5;
                }
                return imageData;
            };
        """)
        
        page = context.new_page()
        
        try:
            links_file = 'article_links.json'
            
            # Phase 1: Collect all links (if not already collected)
            if not os.path.exists(links_file):
                print("\n" + "=" * 60)
                print("PHASE 1: Collecting Article Links")
                print("=" * 60)
                collector = LinkCollector(page)
                article_links = collector.collect_links(config.PUBLICATION_URL, links_file)
                
                if not article_links:
                    print("No links collected. Exiting.")
                    return
            else:
                print(f"\n✓ Found existing links file: {links_file}")
                with open(links_file, 'r', encoding='utf-8') as f:
                    article_links = json.load(f)
                print(f"✓ Loaded {len(article_links)} article links")
            
            # Phase 2: Scrape each article
            print("\n" + "=" * 60)
            print("PHASE 2: Scraping Articles")
            print("=" * 60)
            
            scraper = MediumScraper(page)
            exporter = CSVExporter(config.OUTPUT_CSV)
            
            # Scrape with incremental saving
            articles_data = scraper.scrape_articles_from_links(article_links, exporter)
            
            # Final export (in case incremental saving missed anything)
            if articles_data:
                exporter.export(articles_data)
                print(f"\n✓ Successfully exported {len(articles_data)} articles to {config.OUTPUT_CSV}")
            else:
                print("No articles were scraped. Exiting.")
                
        except KeyboardInterrupt:
            print("\n\nScraping interrupted by user.")
        except Exception as e:
            print(f"\nFatal error: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            browser.close()
    
    print("\n" + "=" * 60)
    print("Scraping completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()

