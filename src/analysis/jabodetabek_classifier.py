"""
Jabodetabek Geo-Classifier
Classifies social media posts into 9 Jabodetabek sub-regions
Based on: location data, hashtags, profile info, and keywords
"""

import re
from typing import Dict, List, Optional


class JabodetabekClassifier:
    def __init__(self):
        """Initialize classifier with region definitions"""
        
        # Define 9 sub-regions with their keywords
        self.regions = {
            'jakarta_pusat': {
                'keywords': ['jakarta pusat', 'jakpus', 'central jakarta', 'monas', 'thamrin', 'sudirman'],
                'hashtags': ['#jakpus', '#jakartapusat', '#centraljkt'],
                'coordinates': {'lat': -6.1745, 'lon': 106.8227}
            },
            'jakarta_selatan': {
                'keywords': ['jakarta selatan', 'jaksel', 'south jakarta', 'senopati', 'kemang', 'blok m', 'kuningan'],
                'hashtags': ['#jaksel', '#jakartaselatan', '#southjkt', '#jakselhits'],
                'coordinates': {'lat': -6.2615, 'lon': 106.8106}
            },
            'jakarta_barat': {
                'keywords': ['jakarta barat', 'jakbar', 'west jakarta', 'grogol', 'kebon jeruk'],
                'hashtags': ['#jakbar', '#jakartabarat', '#westjkt'],
                'coordinates': {'lat': -6.1674, 'lon': 106.7637}
            },
            'jakarta_utara': {
                'keywords': ['jakarta utara', 'jakut', 'north jakarta', 'ancol', 'kelapa gading', 'pantai'],
                'hashtags': ['#jakut', '#jakartautara', '#northjkt'],
                'coordinates': {'lat': -6.1225, 'lon': 106.8895}
            },
            'jakarta_timur': {
                'keywords': ['jakarta timur', 'jaktim', 'east jakarta', 'cakung', 'cipinang'],
                'hashtags': ['#jaktim', '#jakartatimur', '#eastjkt'],
                'coordinates': {'lat': -6.2635, 'lon': 106.8988}
            },
            'bogor': {
                'keywords': ['bogor', 'kota bogor', 'kebun raya', 'bogor kota', 'bogorkekinian'],
                'hashtags': ['#bogor', '#bogorkekinian', '#bogorkota', '#bogorhits'],
                'coordinates': {'lat': -6.5950, 'lon': 106.8167}
            },
            'depok': {
                'keywords': ['depok', 'ui', 'universitas indonesia', 'margonda', 'depokupdate'],
                'hashtags': ['#depok', '#depokupdate', '#depokkota', '#anakmargonda'],
                'coordinates': {'lat': -6.4025, 'lon': 106.7942}
            },
            'tangerang': {
                'keywords': ['tangerang', 'tangsel', 'tangerang selatan', 'bsd', 'alam sutera', 'gading serpong', 'bintaro'],
                'hashtags': ['#tangerang', '#tangsel', '#tangerangselatan', '#tangseltoday', '#bsd'],
                'coordinates': {'lat': -6.2382, 'lon': 106.6318}
            },
            'bekasi': {
                'keywords': ['bekasi', 'kota bekasi', 'summarecon bekasi', 'bekasihits'],
                'hashtags': ['#bekasi', '#bekasihits', '#kotabekasi'],
                'coordinates': {'lat': -6.2349, 'lon': 106.9896}
            }
        }

    def classify_post(self, post: Dict) -> Optional[str]:
        """
        Classify a post into one of the 9 Jabodetabek regions
        
        Args:
            post: Dictionary containing post data (text, location, hashtags, etc.)
        
        Returns:
            Region name or None if cannot classify
        """
        # Extract relevant fields
        text = post.get('text', '').lower()
        user_location = post.get('user', {}).get('location', '').lower() if 'user' in post else ''
        place_name = post.get('place', {}).get('name', '').lower() if 'place' in post else ''
        hashtags = self._extract_hashtags(text)
        
        # Scoring system for each region
        scores = {region: 0 for region in self.regions.keys()}
        
        # Check keywords in text and location
        combined_text = f"{text} {user_location} {place_name}"
        
        for region, data in self.regions.items():
            # Check keywords (weight: 2)
            for keyword in data['keywords']:
                if keyword in combined_text:
                    scores[region] += 2
            
            # Check hashtags (weight: 3)
            for hashtag in data['hashtags']:
                if hashtag.lower() in hashtags or hashtag[1:].lower() in hashtags:
                    scores[region] += 3
        
        # Check GPS coordinates if available (weight: 5)
        if 'coordinates' in post or 'geo' in post:
            lat = post.get('coordinates', {}).get('latitude') or post.get('geo', {}).get('lat')
            lon = post.get('coordinates', {}).get('longitude') or post.get('geo', {}).get('lon')
            
            if lat and lon:
                closest_region = self._find_closest_region(float(lat), float(lon))
                if closest_region:
                    scores[closest_region] += 5
        
        # Get region with highest score
        max_score = max(scores.values())
        
        if max_score > 0:
            # Return region with highest score
            classified_region = max(scores, key=scores.get)
            return classified_region
        
        return None

    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        return re.findall(r'#\w+', text.lower())

    def _find_closest_region(self, lat: float, lon: float) -> Optional[str]:
        """Find closest region based on GPS coordinates using simple distance"""
        min_distance = float('inf')
        closest_region = None
        
        for region, data in self.regions.items():
            region_lat = data['coordinates']['lat']
            region_lon = data['coordinates']['lon']
            
            # Simple Euclidean distance (good enough for small areas)
            distance = ((lat - region_lat)**2 + (lon - region_lon)**2)**0.5
            
            if distance < min_distance:
                min_distance = distance
                closest_region = region
        
        # Only return if within reasonable distance (~0.5 degrees ≈ 55km)
        if min_distance < 0.5:
            return closest_region
        
        return None

    def classify_batch(self, posts: List[Dict]) -> List[Dict]:
        """
        Classify multiple posts
        
        Args:
            posts: List of post dictionaries
        
        Returns:
            List of posts with added 'region' field
        """
        classified_posts = []
        
        for post in posts:
            region = self.classify_post(post)
            post['region'] = region
            classified_posts.append(post)
        
        return classified_posts

    def get_regional_stats(self, posts: List[Dict]) -> Dict:
        """
        Get statistics about regional distribution
        
        Args:
            posts: List of classified posts
        
        Returns:
            Dictionary with regional statistics
        """
        stats = {region: 0 for region in self.regions.keys()}
        stats['unclassified'] = 0
        
        for post in posts:
            region = post.get('region')
            if region:
                stats[region] += 1
            else:
                stats['unclassified'] += 1
        
        return stats


def main():
    """Test the classifier"""
    classifier = JabodetabekClassifier()
    
    # Test posts
    test_posts = [
        {'text': 'Nongkrong di Senopati #jaksel nih', 'user': {'location': 'Jakarta'}},
        {'text': 'UI Depok lagi ramai banget #depokupdate', 'user': {'location': 'Depok'}},
        {'text': 'BSD Tangerang hits! #tangsel', 'user': {'location': 'Tangerang Selatan'}},
        {'text': 'Summarecon Bekasi keren #bekasihits', 'user': {'location': 'Bekasi'}},
    ]
    
    classified = classifier.classify_batch(test_posts)
    
    for post in classified:
        print(f"Text: {post['text']}")
        print(f"Region: {post['region']}")
        print()
    
    stats = classifier.get_regional_stats(classified)
    print("Regional Distribution:")
    for region, count in stats.items():
        if count > 0:
            print(f"  {region}: {count}")


if __name__ == '__main__':
    main()
