"""
Twitter Scraper for Jabodetabek Region
Scrapes tweets with high engagement and geo-filtering
"""

import os
import json
import tweepy
from datetime import datetime, timedelta
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()


class TwitterScraper:
    def __init__(self):
        """Initialize Twitter API client"""
        self.client = tweepy.Client(
            bearer_token=os.getenv('TWITTER_BEARER_TOKEN'),
            consumer_key=os.getenv('TWITTER_API_KEY'),
            consumer_secret=os.getenv('TWITTER_API_SECRET'),
            access_token=os.getenv('TWITTER_ACCESS_TOKEN'),
            access_token_secret=os.getenv('TWITTER_ACCESS_SECRET'),
            wait_on_rate_limit=True
        )
        
        self.min_engagement = int(os.getenv('MIN_TWITTER_ENGAGEMENT', 1000))
        self.center_lat = float(os.getenv('JABODETABEK_CENTER_LAT', -6.2088))
        self.center_lon = float(os.getenv('JABODETABEK_CENTER_LON', 106.8456))
        self.radius_km = int(os.getenv('JABODETABEK_RADIUS_KM', 50))
        
        # Jabodetabek-specific keywords and hashtags
        self.location_keywords = [
            'Jakarta', 'Bogor', 'Depok', 'Tangerang', 'Bekasi',
            'Jaksel', 'Jakpus', 'Jakbar', 'Jaktim', 'Jakut',
            'Tangsel', 'Tangerang Selatan', 'Depok', 'Bogor'
        ]
        
        self.hashtags = [
            '#jakartahits', '#depokupdate', '#tangseltoday', 
            '#bogorkekinian', '#bekasihits', '#jakartakekinian',
            '#anakjakarta', '#anakdepok', '#anaktangsel'
        ]

    def scrape_tweets(self, days_back=1, max_results=100):
        """
        Scrape tweets from Jabodetabek region
        
        Args:
            days_back: Number of days to look back
            max_results: Maximum number of tweets per query
        
        Returns:
            List of tweet dictionaries
        """
        tweets_data = []
        start_time = datetime.utcnow() - timedelta(days=days_back)
        
        # Build search query
        query = self._build_query()
        
        print(f"Searching tweets: {query}")
        
        try:
            # Search recent tweets
            response = self.client.search_recent_tweets(
                query=query,
                max_results=max_results,
                start_time=start_time,
                tweet_fields=['created_at', 'public_metrics', 'geo', 'lang', 'context_annotations'],
                user_fields=['location', 'description', 'public_metrics'],
                expansions=['author_id', 'geo.place_id']
            )
            
            if response.data:
                # Extract user info
                users = {user.id: user for user in response.includes.get('users', [])} if response.includes else {}
                places = {place.id: place for place in response.includes.get('places', [])} if response.includes else {}
                
                for tweet in response.data:
                    # Filter by engagement
                    metrics = tweet.public_metrics
                    total_engagement = metrics['like_count'] + metrics['retweet_count']
                    
                    if total_engagement >= self.min_engagement:
                        user = users.get(tweet.author_id)
                        place = places.get(tweet.geo.get('place_id')) if tweet.geo else None
                        
                        tweet_dict = {
                            'id': tweet.id,
                            'text': tweet.text,
                            'created_at': tweet.created_at.isoformat(),
                            'likes': metrics['like_count'],
                            'retweets': metrics['retweet_count'],
                            'replies': metrics['reply_count'],
                            'engagement': total_engagement,
                            'language': tweet.lang,
                            'user': {
                                'id': user.id if user else None,
                                'username': user.username if user else None,
                                'location': user.location if user else None,
                                'description': user.description if user else None,
                                'followers': user.public_metrics['followers_count'] if user else 0
                            },
                            'place': {
                                'name': place.full_name if place else None,
                                'country': place.country if place else None
                            } if place else None,
                            'platform': 'twitter'
                        }
                        
                        tweets_data.append(tweet_dict)
                
                print(f"Scraped {len(tweets_data)} tweets from Twitter")
            else:
                print("No tweets found")
                
        except tweepy.TweepyException as e:
            print(f"Twitter API Error: {e}")
        
        return tweets_data

    def _build_query(self):
        """Build Twitter search query for Jabodetabek region"""
        # Combine location keywords and hashtags
        location_query = ' OR '.join(self.location_keywords)
        hashtag_query = ' OR '.join(self.hashtags)
        
        # Language filter for Indonesian
        query = f"({location_query} OR {hashtag_query}) lang:id -is:retweet"
        
        return query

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
    tweets = scraper.scrape_tweets(days_back=1, max_results=100)
    
    if tweets:
        scraper.save_tweets(tweets)
    else:
        print("No tweets to save")


if __name__ == '__main__':
    main()
