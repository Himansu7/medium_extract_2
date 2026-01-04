"""
CSV exporter for scraped Medium articles
Formats data for Webflow CRM import
Supports incremental saving
"""

import csv
import os
from typing import List, Dict


class CSVExporter:
    """Exports article data to CSV format for Webflow"""
    
    def __init__(self, output_file='medium_articles.csv'):
        self.output_file = output_file
        self.fieldnames = [
            'blog title',
            'blog content as rich text',
            'author name as plaintext',
            'publication date',
            'tags'
        ]
        self.existing_titles = set()
        self._load_existing()
    
    def _load_existing(self):
        """Load existing titles to avoid duplicates"""
        if os.path.exists(self.output_file):
            try:
                with open(self.output_file, 'r', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        self.existing_titles.add(row.get('blog title', '').strip())
            except:
                pass
    
    def append(self, article: Dict):
        """Append a single article to CSV (incremental save)"""
        title = article.get('title', '').strip()
        if title in self.existing_titles:
            return False
        
        file_exists = os.path.exists(self.output_file)
        
        try:
            with open(self.output_file, 'a', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=self.fieldnames)
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow({
                    'blog title': article.get('title', ''),
                    'blog content as rich text': article.get('content', ''),
                    'author name as plaintext': article.get('author', ''),
                    'publication date': article.get('publication_date', ''),
                    'tags': article.get('tags', '')
                })
            
            self.existing_titles.add(title)
            return True
        except Exception as e:
            print(f"Error appending to CSV: {str(e)}")
            return False
    
    def export(self, articles_data: List[Dict]):
        """Export scraped data to CSV file"""
        if not articles_data:
            print("No data to export!")
            return False
        
        print(f"\nExporting {len(articles_data)} articles to {self.output_file}...")
        
        try:
            file_exists = os.path.exists(self.output_file)
            with open(self.output_file, 'a' if file_exists else 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=self.fieldnames)
                if not file_exists:
                    writer.writeheader()
                
                new_count = 0
                for article in articles_data:
                    title = article.get('title', '').strip()
                    if title not in self.existing_titles:
                        writer.writerow({
                            'blog title': article.get('title', ''),
                            'blog content as rich text': article.get('content', ''),
                            'author name as plaintext': article.get('author', ''),
                            'publication date': article.get('publication_date', ''),
                            'tags': article.get('tags', '')
                        })
                        self.existing_titles.add(title)
                        new_count += 1
                
                print(f"✓ Added {new_count} new articles to {self.output_file}")
                return True
        except Exception as e:
            print(f"Error exporting to CSV: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

