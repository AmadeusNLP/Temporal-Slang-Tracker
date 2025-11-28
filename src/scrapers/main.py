"""
Main Scraper Orchestrator
Coordinates all scrapers and saves combined data
"""

import os
import json
import asyncio
from datetime import datetime
from pathlib import Path

# Import individual scrapers
from twitter import TwitterScraper
from tiktok import TikTokScraper
from instagram import InstagramScraper


class ScraperOrchestrator:
    def __init__(self):
        """Initialize orchestrator with all scrapers"""
        self.twitter_scraper = TwitterScraper()
        self.tiktok_scraper = TikTokScraper()
        self.instagram_scraper = InstagramScraper()
        
        self.output_dir = 'data/raw'
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

    async def run_all_scrapers(self):
        """Run all scrapers and combine results"""
        print("="*60)
        print("Starting Jabodetabek Slang Scraping Pipeline")
        print("="*60)
        
        all_data = {
            'twitter': [],
            'tiktok': [],
            'instagram': [],
            'metadata': {
                'scraped_at': datetime.now().isoformat(),
                'total_items': 0
            }
        }
        
        # Scrape Twitter
        print("\n[1/3] Scraping Twitter...")
        try:
            tweets = self.twitter_scraper.scrape_tweets(days_back=1, max_results=100)
            all_data['twitter'] = tweets
            print(f"✓ Twitter: {len(tweets)} tweets collected")
        except Exception as e:
            print(f"✗ Twitter scraping failed: {e}")
        
        # Scrape TikTok
        print("\n[2/3] Scraping TikTok...")
        try:
            videos = await self.tiktok_scraper.scrape_videos(max_per_hashtag=10)
            all_data['tiktok'] = videos
            print(f"✓ TikTok: {len(videos)} videos collected")
        except Exception as e:
            print(f"✗ TikTok scraping failed: {e}")
        
        # Scrape Instagram
        print("\n[3/3] Scraping Instagram...")
        try:
            posts = await self.instagram_scraper.scrape_posts(max_per_hashtag=10)
            all_data['instagram'] = posts
            print(f"✓ Instagram: {len(posts)} posts collected")
        except Exception as e:
            print(f"✗ Instagram scraping failed: {e}")
        
        # Update metadata
        all_data['metadata']['total_items'] = (
            len(all_data['twitter']) + 
            len(all_data['tiktok']) + 
            len(all_data['instagram'])
        )
        
        print("\n" + "="*60)
        print(f"Scraping Complete! Total items: {all_data['metadata']['total_items']}")
        print("="*60)
        
        return all_data

    def save_combined_data(self, data):
        """Save all scraped data to a single JSON file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{self.output_dir}/combined_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ Saved combined data to: {filename}")
        return filename

    def extract_text_content(self, data):
        """Extract all text content for analysis"""
        texts = []
        
        # Extract from Twitter
        for tweet in data.get('twitter', []):
            texts.append({
                'text': tweet.get('text', ''),
                'platform': 'twitter',
                'engagement': tweet.get('engagement', 0),
                'user_location': tweet.get('user', {}).get('location', '')
            })
        
        # Extract from TikTok
        for video in data.get('tiktok', []):
            texts.append({
                'text': video.get('description', ''),
                'platform': 'tiktok',
                'engagement': video.get('engagement', 0),
                'hashtag_source': video.get('hashtag_source', '')
            })
        
        # Extract from Instagram
        for post in data.get('instagram', []):
            texts.append({
                'text': post.get('caption', ''),
                'platform': 'instagram',
                'engagement': 0,  # Limited data without auth
                'hashtag_source': post.get('hashtag_source', '')
            })
        
        return texts

    def save_text_corpus(self, texts):
        """Save extracted text corpus for NLP processing"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{self.output_dir}/text_corpus_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(texts, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Saved text corpus to: {filename}")
        return filename


async def main():
    """Main execution function"""
    orchestrator = ScraperOrchestrator()
    
    # Run all scrapers
    data = await orchestrator.run_all_scrapers()
    
    # Save combined data
    orchestrator.save_combined_data(data)
    
    # Extract and save text corpus
    texts = orchestrator.extract_text_content(data)
    orchestrator.save_text_corpus(texts)
    
    print("\n✓ Pipeline complete!")


if __name__ == '__main__':
    asyncio.run(main())
