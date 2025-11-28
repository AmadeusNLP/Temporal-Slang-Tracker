"""
Instagram Scraper for Jabodetabek Region
Scrapes Instagram posts with location tags
Note: Instagram scraping is challenging due to login requirements
This is a basic implementation that may need authentication
"""

import os
import json
import asyncio
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv()


class InstagramScraper:
    def __init__(self):
        """Initialize Instagram scraper"""
        self.min_likes = int(os.getenv('MIN_INSTAGRAM_LIKES', 5000))
        
        # Jabodetabek location tags
        self.locations = [
            'Jakarta', 'Depok', 'Tangerang', 'Bekasi', 'Bogor',
            'South Jakarta', 'Central Jakarta'
        ]
        
        # Popular hashtags
        self.hashtags = [
            'jakartahits', 'jakarta', 'depokupdate', 'tangerang',
            'bekasihits', 'bogorkekinian', 'jaksel', 'tangsel'
        ]

    async def scrape_hashtag(self, hashtag, max_posts=20):
        """
        Scrape posts from a specific hashtag
        
        Args:
            hashtag: Hashtag to scrape (without #)
            max_posts: Maximum number of posts to scrape
        
        Returns:
            List of post dictionaries
        """
        posts_data = []
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                url = f'https://www.instagram.com/explore/tags/{hashtag}/'
                print(f"Scraping Instagram hashtag: #{hashtag}")
                
                await page.goto(url, wait_until='networkidle', timeout=30000)
                await asyncio.sleep(3)
                
                # Note: Instagram requires login for full access
                # This basic scraper gets publicly available data only
                
                # Scroll to load more posts
                for _ in range(2):
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    await asyncio.sleep(2)
                
                # Extract visible post data
                # Note: Actual selectors will vary and Instagram frequently changes them
                posts = await page.query_selector_all('article a[href*="/p/"]')
                
                for i, post in enumerate(posts[:max_posts]):
                    try:
                        post_url = await post.get_attribute('href')
                        if post_url:
                            full_url = f"https://www.instagram.com{post_url}"
                            
                            # Basic post data (limited without login)
                            post_data = {
                                'id': f"instagram_{datetime.now().timestamp()}_{i}",
                                'url': full_url,
                                'hashtag_source': hashtag,
                                'scraped_at': datetime.now().isoformat(),
                                'platform': 'instagram'
                            }
                            
                            posts_data.append(post_data)
                    
                    except Exception as e:
                        print(f"Error extracting post: {e}")
                        continue
                
                print(f"Scraped {len(posts_data)} posts from #{hashtag}")
                
            except Exception as e:
                print(f"Error scraping hashtag {hashtag}: {e}")
            
            finally:
                await browser.close()
        
        return posts_data

    async def scrape_posts(self, max_per_hashtag=15):
        """
        Scrape posts from all Jabodetabek hashtags
        
        Args:
            max_per_hashtag: Maximum posts per hashtag
        
        Returns:
            List of all scraped posts
        """
        all_posts = []
        
        for hashtag in self.hashtags:
            posts = await self.scrape_hashtag(hashtag, max_per_hashtag)
            all_posts.extend(posts)
            await asyncio.sleep(5)  # Rate limiting
        
        print(f"Total Instagram posts: {len(all_posts)}")
        return all_posts

    def save_posts(self, posts, output_dir='data/raw'):
        """Save scraped posts to JSON file"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{output_dir}/instagram_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(posts, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(posts)} posts to {filename}")
        return filename


async def main():
    """Main execution function"""
    print("Note: Instagram scraping is limited without authentication")
    print("For production use, consider using official Instagram API or authenticated scraping")
    
    scraper = InstagramScraper()
    posts = await scraper.scrape_posts(max_per_hashtag=10)
    
    if posts:
        scraper.save_posts(posts)
    else:
        print("No posts to save")


if __name__ == '__main__':
    asyncio.run(main())
