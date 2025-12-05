"""
Twitter Scraper for Jabodetabek Region
Scrapes tweets with high engagement using Playwright browser automation
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv
from pathlib import Path
from playwright.async_api import async_playwright
from collections import Counter
import re

load_dotenv()


class TwitterScraper:
    def __init__(self):
        """Initialize Twitter Playwright scraper"""
        self.min_engagement = int(os.getenv('MIN_TWITTER_ENGAGEMENT', 100))
        self.center_lat = float(os.getenv('JABODETABEK_CENTER_LAT', -6.2088))
        self.center_lon = float(os.getenv('JABODETABEK_CENTER_LON', 106.8456))
        self.radius_km = int(os.getenv('JABODETABEK_RADIUS_KM', 50))
        self.relevance_hashtags = int(os.getenv('RELEVANCE_HASHTAGS', 10))
        self.scroll_attempts = int(os.getenv('TWITTER_SCROLL_ATTEMPTS', 5))
        
        self.location_keywords = [
            'Jakarta', 'Bogor', 'Depok', 'Tangerang', 'Bekasi',
            'Jaksel', 'Jakpus', 'Jakbar', 'Jaktim', 'Jakut',
            'Tangsel', 'Tangerang Selatan', 'Depok', 'Bogor'
        ]
        
        self.default_hashtags = [
            '#jakartahits', '#depokupdate', '#tangseltoday', 
            '#bogorkekinian', '#bekasihits', '#jakartakekinian',
            '#anakjakarta', '#anakdepok', '#anaktangsel'
        ]
        
        self.trending_hashtags = []
        self.browser = None
        self.page = None
    
    async def load_trending_hashtags(self, data_dir='data/raw'):
        """
        Analyze previous scraped data to find trending hashtags
        
        Args:
            data_dir: Directory containing previous tweet data
        
        Returns:
            List of trending hashtags sorted by frequency
        """
        hashtag_counter = Counter()
        
        try:
            data_path = Path(data_dir)
            if not data_path.exists():
                print(f"Data directory {data_dir} not found. Using default hashtags.")
                self.trending_hashtags = self.default_hashtags
                return self.default_hashtags
            
            json_files = list(data_path.glob('twitter_*.json'))
            
            if not json_files:
                print("No previous tweet data found. Using default hashtags.")
                self.trending_hashtags = self.default_hashtags
                return self.default_hashtags
            
            recent_files = sorted(json_files)[-10:]
            
            for json_file in recent_files:
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        tweets = json.load(f)
                        for tweet in tweets:
                            text = tweet.get('text', '')
                            hashtags = re.findall(r'#\w+', text.lower())
                            hashtag_counter.update(hashtags)
                except Exception as e:
                    print(f"Error reading {json_file}: {e}")
                    continue
            
            top_hashtags = [tag for tag, count in hashtag_counter.most_common(self.relevance_hashtags)]
            
            if top_hashtags:
                self.trending_hashtags = top_hashtags
                print(f"Loaded {len(top_hashtags)} trending hashtags from historical data")
                return top_hashtags
            else:
                self.trending_hashtags = self.default_hashtags
                return self.default_hashtags
                
        except Exception as e:
            print(f"Error loading trending hashtags: {e}. Using defaults.")
            self.trending_hashtags = self.default_hashtags
            return self.default_hashtags
    
    def _decide_hashtags_to_use(self):
        """Decide which hashtags to prioritize based on trends"""
        return self.trending_hashtags if self.trending_hashtags else self.default_hashtags

    async def scrape_tweets(self, days_back=1, max_results=100):
        """
        Scrape tweets from Jabodetabek region using Playwright
        
        Args:
            days_back: Number of days to look back
            max_results: Maximum number of tweets to collect
        
        Returns:
            List of tweet dictionaries
        """
        await self.load_trending_hashtags()
        
        tweets_data = []
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                await page.set_extra_http_headers({
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                })
                
                query = self._build_query()
                search_url = f"https://twitter.com/search?q={query}&f=live"
                
                print(f"Navigating to: {search_url}")
                
                await page.goto(search_url, wait_until='networkidle', timeout=60000)
                await page.wait_for_selector('[data-testid="tweet"]', timeout=30000)
                
                previous_height = 0
                tweets_seen = set()
                
                for _ in range(self.scroll_attempts):
                    tweets = await page.locator('[data-testid="tweet"]').all()
                    
                    for tweet_elem in tweets:
                        try:
                            tweet_id = await tweet_elem.get_attribute('data-testid')
                            
                            if tweet_id in tweets_seen:
                                continue
                            tweets_seen.add(tweet_id)
                            
                            tweet_text = None
                            try:
                                tweet_text = await tweet_elem.locator('[data-testid="tweetText"]').text_content()
                            except:
                                pass
                            
                            if not tweet_text:
                                continue

                            likes = await self._extract_metric(tweet_elem, 'Like')
                            retweets = await self._extract_metric(tweet_elem, 'Retweet')
                            replies = await self._extract_metric(tweet_elem, 'Reply')
                            
                            total_engagement = likes + retweets
                            

                            if total_engagement >= self.min_engagement:
                                user_info = await self._extract_user_info(tweet_elem)
                                
                                timestamp = None
                                try:
                                    timestamp_elem = await tweet_elem.locator('time').get_attribute('datetime')
                                    timestamp = timestamp_elem
                                except:
                                    timestamp = datetime.now().isoformat()
                                
                                tweet_dict = {
                                    'id': tweet_id,
                                    'text': tweet_text,
                                    'created_at': timestamp,
                                    'likes': likes,
                                    'retweets': retweets,
                                    'replies': replies,
                                    'engagement': total_engagement,
                                    'language': 'id',
                                    'user': user_info,
                                    'platform': 'twitter',
                                    'scraped_at': datetime.now().isoformat()
                                }
                                
                                tweets_data.append(tweet_dict)
                        except Exception as e:
                            print(f"Error extracting tweet: {e}")
                            continue
                    
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    await page.wait_for_timeout(2000)  # Wait for content to load
                    
                    # Check if page height changed
                    new_height = await page.evaluate('document.documentElement.scrollHeight')
                    if new_height == previous_height:
                        break
                    previous_height = new_height
                    
                    if len(tweets_data) >= max_results:
                        break
                
                await browser.close()
                
                print(f"Scraped {len(tweets_data)} tweets from Twitter")
                
        except Exception as e:
            print(f"Twitter Scraping Error: {e}")
        
        return tweets_data[:max_results]

    def _build_query(self):
        """Build Twitter search query for Jabodetabek region"""
        # Get hashtags to use (trending or default)
        hashtags = self._decide_hashtags_to_use()
        
        # Combine location keywords and hashtags
        location_query = ' OR '.join(self.location_keywords)
        hashtag_query = ' OR '.join(hashtags)
        
        # Language filter for Indonesian
        query = f"({location_query} OR {hashtag_query}) lang:id -is:retweet"
        
        return query

    async def _extract_metric(self, tweet_elem, metric_type):
        """
        Extract engagement metric from tweet element
        
        Args:
            tweet_elem: Playwright element for the tweet
            metric_type: Type of metric ('Like', 'Retweet', 'Reply')
        
        Returns:
            Count of the metric
        """
        try:
            metrics = await tweet_elem.locator(f'[aria-label*="{metric_type}"]').all()
            if metrics:
                text = await metrics[0].get_attribute('aria-label')
                if text:
                    # Extract number from "X Like" format
                    number = ''.join(filter(str.isdigit, text.split()[0]))
                    return int(number) if number else 0
        except:
            pass
        return 0

    async def _extract_user_info(self, tweet_elem):
        """
        Extract user information from tweet element
        
        Args:
            tweet_elem: Playwright element for the tweet
        
        Returns:
            Dictionary with user information
        """
        user_info = {
            'username': None,
            'display_name': None,
            'followers': None
        }
        
        try:
            username_elem = await tweet_elem.locator('a[href*="/"]').first.get_attribute('href')
            if username_elem:
                user_info['username'] = username_elem.split('/')[-1]
        except:
            pass
        
        return user_info
    
    def save_tweets(self, tweets, output_dir='data/raw'):
        """Save scraped tweets to JSON file"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{output_dir}/twitter_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(tweets, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(tweets)} tweets to {filename}")
        return filename


def main():
    """Main execution function"""
    scraper = TwitterScraper()
    tweets = asyncio.run(scraper.scrape_tweets(days_back=1, max_results=100))
    
    if tweets:
        scraper.save_tweets(tweets)
    else:
        print("No tweets to save")


if __name__ == '__main__':
    main()
