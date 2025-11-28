"""
TikTok Scraper for Jabodetabek Region
Scrapes TikTok videos with high engagement from Jabodetabek creators
Note: This uses Playwright for web scraping as TikTok doesn't have a public API
"""

import os
import json
import asyncio
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv()


class TikTokScraper:
    def __init__(self):
        """Initialize TikTok scraper"""
        self.min_views = int(os.getenv('MIN_TIKTOK_VIEWS', 10000))
        
        # Jabodetabek-specific hashtags
        self.hashtags = [
            'jakartahits', 'jakarta', 'depok', 'tangerang', 
            'bekasi', 'bogor', 'jaksel', 'tangsel',
            'jakartakekinian', 'anakjakarta', 'fyp', 'fypindonesia'
        ]
        
        # Location keywords for bio filtering
        self.location_keywords = [
            'Jakarta', 'Bogor', 'Depok', 'Tangerang', 'Bekasi',
            'Jaksel', 'Jakpus', 'Jakbar', 'Jaktim', 'Jakut'
        ]

    async def scrape_hashtag(self, hashtag, max_videos=20):
        """
        Scrape videos from a specific hashtag
        
        Args:
            hashtag: Hashtag to scrape (without #)
            max_videos: Maximum number of videos to scrape
        
        Returns:
            List of video dictionaries
        """
        videos_data = []
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                url = f'https://www.tiktok.com/tag/{hashtag}'
                print(f"Scraping TikTok hashtag: #{hashtag}")
                
                await page.goto(url, wait_until='networkidle', timeout=30000)
                await asyncio.sleep(3)  # Wait for content to load
                
                # Scroll to load more videos
                for _ in range(3):
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    await asyncio.sleep(2)
                
                # Extract video data
                videos = await page.query_selector_all('[data-e2e="challenge-item"]')
                
                for video in videos[:max_videos]:
                    try:
                        video_data = await self._extract_video_data(video, page)
                        
                        if video_data and video_data.get('views', 0) >= self.min_views:
                            video_data['hashtag_source'] = hashtag
                            video_data['platform'] = 'tiktok'
                            videos_data.append(video_data)
                    except Exception as e:
                        print(f"Error extracting video: {e}")
                        continue
                
                print(f"Scraped {len(videos_data)} videos from #{hashtag}")
                
            except Exception as e:
                print(f"Error scraping hashtag {hashtag}: {e}")
            
            finally:
                await browser.close()
        
        return videos_data

    async def _extract_video_data(self, video_element, page):
        """Extract data from a video element"""
        try:
            # Extract basic video info
            description = await video_element.eval_on_selector(
                '[data-e2e="video-desc"]', 
                'el => el.textContent'
            ) if await video_element.query_selector('[data-e2e="video-desc"]') else ''
            
            # Extract creator info
            creator = await video_element.eval_on_selector(
                '[data-e2e="video-author-uniqueid"]',
                'el => el.textContent'
            ) if await video_element.query_selector('[data-e2e="video-author-uniqueid"]') else ''
            
            # Extract engagement metrics (these selectors may need adjustment)
            likes = await self._extract_count(video_element, '[data-e2e="like-count"]')
            comments = await self._extract_count(video_element, '[data-e2e="comment-count"]')
            shares = await self._extract_count(video_element, '[data-e2e="share-count"]')
            
            # Estimate views based on engagement (TikTok doesn't always show views)
            # Rough estimate: views = likes * 100 (typical engagement rate ~1%)
            estimated_views = likes * 100 if likes > 0 else 0
            
            video_data = {
                'id': f"tiktok_{datetime.now().timestamp()}",
                'description': description,
                'creator': creator,
                'likes': likes,
                'comments': comments,
                'shares': shares,
                'views': estimated_views,
                'engagement': likes + comments + shares,
                'scraped_at': datetime.now().isoformat()
            }
            
            return video_data
            
        except Exception as e:
            print(f"Error extracting video data: {e}")
            return None

    async def _extract_count(self, element, selector):
        """Extract and parse engagement count"""
        try:
            count_text = await element.eval_on_selector(
                selector,
                'el => el.textContent'
            ) if await element.query_selector(selector) else '0'
            
            # Convert K, M notations to numbers
            count_text = count_text.strip().upper()
            if 'K' in count_text:
                return int(float(count_text.replace('K', '')) * 1000)
            elif 'M' in count_text:
                return int(float(count_text.replace('M', '')) * 1000000)
            else:
                return int(count_text) if count_text.isdigit() else 0
        except:
            return 0

    async def scrape_videos(self, max_per_hashtag=20):
        """
        Scrape videos from all Jabodetabek hashtags
        
        Args:
            max_per_hashtag: Maximum videos per hashtag
        
        Returns:
            List of all scraped videos
        """
        all_videos = []
        
        for hashtag in self.hashtags:
            videos = await self.scrape_hashtag(hashtag, max_per_hashtag)
            all_videos.extend(videos)
            await asyncio.sleep(5)  # Rate limiting
        
        # Remove duplicates based on description similarity
        unique_videos = self._deduplicate_videos(all_videos)
        
        print(f"Total unique TikTok videos: {len(unique_videos)}")
        return unique_videos

    def _deduplicate_videos(self, videos):
        """Remove duplicate videos"""
        seen_descriptions = set()
        unique_videos = []
        
        for video in videos:
            desc = video.get('description', '')
            if desc and desc not in seen_descriptions:
                seen_descriptions.add(desc)
                unique_videos.append(video)
        
        return unique_videos

    def save_videos(self, videos, output_dir='data/raw'):
        """Save scraped videos to JSON file"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{output_dir}/tiktok_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(videos, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(videos)} videos to {filename}")
        return filename


async def main():
    """Main execution function"""
    scraper = TikTokScraper()
    videos = await scraper.scrape_videos(max_per_hashtag=10)
    
    if videos:
        scraper.save_videos(videos)
    else:
        print("No videos to save")


if __name__ == '__main__':
    asyncio.run(main())
