"""
Diffusion Model for Slang Spread Analysis
Tracks how slang terms spread across Jabodetabek regions over time
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict


class SlangDiffusionModel:
    def __init__(self):
        """Initialize diffusion model"""
        self.regions = [
            'jakarta_pusat', 'jakarta_selatan', 'jakarta_barat',
            'jakarta_utara', 'jakarta_timur', 'bogor', 'depok',
            'tangerang', 'bekasi'
        ]
        
        # Regional connectivity (adjacency matrix concept)
        # Regions closer or better connected spread faster
        self.connectivity = {
            'jakarta_selatan': ['jakarta_pusat', 'depok', 'tangerang'],
            'jakarta_pusat': ['jakarta_selatan', 'jakarta_barat', 'jakarta_timur', 'jakarta_utara'],
            'jakarta_barat': ['jakarta_pusat', 'tangerang'],
            'jakarta_utara': ['jakarta_pusat', 'jakarta_timur', 'bekasi'],
            'jakarta_timur': ['jakarta_pusat', 'jakarta_utara', 'bekasi'],
            'bogor': ['depok', 'jakarta_timur'],
            'depok': ['jakarta_selatan', 'bogor'],
            'tangerang': ['jakarta_barat', 'jakarta_selatan'],
            'bekasi': ['jakarta_timur', 'jakarta_utara']
        }

    def track_spread_pattern(self, posts: List[Dict], term: str) -> Dict:
        """
        Track how a slang term spreads across regions over time
        
        Args:
            posts: List of classified posts with timestamps and regions
            term: Slang term to track
        
        Returns:
            Dict with spread pattern data
        """
        term = term.lower()
        
        # Filter posts containing the term
        relevant_posts = [
            p for p in posts 
            if term in p.get('text', '').lower() and p.get('region')
        ]
        
        if not relevant_posts:
            return {'error': 'No posts found with this term'}
        
        # Group by region and date
        regional_timeline = defaultdict(list)
        
        for post in relevant_posts:
            region = post.get('region')
            timestamp = pd.to_datetime(post.get('created_at') or post.get('scraped_at'))
            
            if region and timestamp:
                regional_timeline[region].append(timestamp)
        
        # Calculate first appearance in each region
        first_appearances = {}
        for region, timestamps in regional_timeline.items():
            first_appearances[region] = min(timestamps).strftime('%Y-%m-%d')
        
        # Determine origin region (earliest appearance)
        origin_region = min(first_appearances, key=first_appearances.get)
        origin_date = first_appearances[origin_region]
        
        # Calculate spread velocity (days to reach each region)
        spread_velocity = {}
        origin_dt = pd.to_datetime(origin_date)
        
        for region, date_str in first_appearances.items():
            region_dt = pd.to_datetime(date_str)
            days_diff = (region_dt - origin_dt).days
            spread_velocity[region] = days_diff
        
        # Calculate regional adoption rates
        regional_counts = {region: len(timestamps) for region, timestamps in regional_timeline.items()}
        total_posts = sum(regional_counts.values())
        regional_popularity = {
            region: round(count / total_posts, 2)
            for region, count in regional_counts.items()
        }
        
        return {
            'term': term,
            'origin_region': origin_region,
            'origin_date': origin_date,
            'spread_pattern': first_appearances,
            'spread_velocity': spread_velocity,
            'regional_popularity': regional_popularity,
            'total_posts': total_posts,
            'regions_reached': len(first_appearances)
        }

    def calculate_diffusion_rate(self, spread_pattern: Dict) -> float:
        """
        Calculate overall diffusion rate (regions per day)
        
        Args:
            spread_pattern: Output from track_spread_pattern
        
        Returns:
            Diffusion rate as float
        """
        if 'error' in spread_pattern:
            return 0.0
        
        spread_velocity = spread_pattern.get('spread_velocity', {})
        
        # Calculate average days to spread
        days_list = [days for days in spread_velocity.values() if days > 0]
        
        if not days_list:
            return 0.0
        
        avg_days = np.mean(days_list)
        regions_reached = len(spread_velocity) - 1  # Exclude origin
        
        if avg_days == 0:
            return float('inf')
        
        return round(regions_reached / avg_days, 3)

    def predict_next_regions(self, spread_pattern: Dict) -> List[str]:
        """
        Predict which regions the slang will spread to next
        
        Args:
            spread_pattern: Output from track_spread_pattern
        
        Returns:
            List of predicted next regions
        """
        if 'error' in spread_pattern:
            return []
        
        reached_regions = set(spread_pattern.get('spread_pattern', {}).keys())
        unreached_regions = set(self.regions) - reached_regions
        
        # Score unreached regions based on connectivity to reached regions
        scores = {}
        for unreached in unreached_regions:
            score = 0
            connected_to = self.connectivity.get(unreached, [])
            
            # Count connections to already reached regions
            for reached in reached_regions:
                if reached in connected_to:
                    score += 1
            
            scores[unreached] = score
        
        # Sort by score (highest first)
        predicted = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        return [region for region, score in predicted if score > 0]

    def compare_platform_diffusion(self, posts: List[Dict], term: str) -> Dict:
        """
        Compare diffusion speed across different platforms
        
        Args:
            posts: List of posts with platform info
            term: Slang term to analyze
        
        Returns:
            Dict comparing platforms
        """
        platforms = ['twitter', 'tiktok', 'instagram']
        comparison = {}
        
        for platform in platforms:
            platform_posts = [p for p in posts if p.get('platform') == platform]
            
            if platform_posts:
                spread = self.track_spread_pattern(platform_posts, term)
                
                if 'error' not in spread:
                    comparison[platform] = {
                        'regions_reached': spread.get('regions_reached', 0),
                        'diffusion_rate': self.calculate_diffusion_rate(spread),
                        'origin_region': spread.get('origin_region'),
                        'days_active': len(spread.get('spread_pattern', {}))
                    }
        
        return comparison

    def generate_diffusion_timeline(self, posts: List[Dict], term: str) -> pd.DataFrame:
        """
        Generate day-by-day diffusion timeline
        
        Args:
            posts: List of posts
            term: Slang term
        
        Returns:
            DataFrame with daily regional counts
        """
        term = term.lower()
        relevant_posts = [
            p for p in posts 
            if term in p.get('text', '').lower() and p.get('region')
        ]
        
        if not relevant_posts:
            return pd.DataFrame()
        
        # Create dataframe
        data = []
        for post in relevant_posts:
            data.append({
                'date': pd.to_datetime(post.get('created_at') or post.get('scraped_at')),
                'region': post.get('region')
            })
        
        df = pd.DataFrame(data)
        
        # Pivot to get regions as columns, dates as rows
        timeline = df.groupby(['date', 'region']).size().unstack(fill_value=0)
        timeline = timeline.cumsum()  # Cumulative to show spread
        
        return timeline

    def calculate_viral_coefficient(self, spread_pattern: Dict) -> float:
        """
        Calculate viral coefficient (how many new regions per existing region)
        
        Args:
            spread_pattern: Output from track_spread_pattern
        
        Returns:
            Viral coefficient
        """
        if 'error' in spread_pattern:
            return 0.0
        
        regions_reached = spread_pattern.get('regions_reached', 1)
        
        # Simple viral coefficient: total regions / sqrt(time)
        spread_velocity = spread_pattern.get('spread_velocity', {})
        max_days = max(spread_velocity.values()) if spread_velocity else 1
        
        if max_days == 0:
            return float('inf')
        
        coefficient = regions_reached / np.sqrt(max_days)
        return round(coefficient, 2)


def main():
    """Test diffusion model"""
    # Sample posts with regional and temporal data
    test_posts = [
        {'text': 'Gass poll ke mall', 'region': 'jakarta_selatan', 'created_at': '2024-06-10', 'platform': 'tiktok'},
        {'text': 'Gass poll ah', 'region': 'jakarta_pusat', 'created_at': '2024-06-12', 'platform': 'tiktok'},
        {'text': 'Gass poll bareng temen', 'region': 'jakarta_selatan', 'created_at': '2024-06-11', 'platform': 'twitter'},
        {'text': 'Yuk gass poll', 'region': 'depok', 'created_at': '2024-06-15', 'platform': 'tiktok'},
        {'text': 'Gass poll ke UI', 'region': 'depok', 'created_at': '2024-06-16', 'platform': 'twitter'},
        {'text': 'Gass poll gass', 'region': 'tangerang', 'created_at': '2024-06-18', 'platform': 'instagram'},
        {'text': 'Gass poll BSD', 'region': 'tangerang', 'created_at': '2024-06-19', 'platform': 'tiktok'},
        {'text': 'Gass poll ke Bekasi', 'region': 'bekasi', 'created_at': '2024-06-20', 'platform': 'twitter'},
    ]
    
    model = SlangDiffusionModel()
    
    # Track spread pattern
    spread = model.track_spread_pattern(test_posts, 'gass poll')
    
    print("="*60)
    print("DIFFUSION ANALYSIS: 'gass poll'")
    print("="*60)
    print(f"\nOrigin: {spread.get('origin_region')} on {spread.get('origin_date')}")
    print(f"Regions Reached: {spread.get('regions_reached')}")
    print(f"Total Posts: {spread.get('total_posts')}")
    
    print("\nSpread Timeline:")
    for region, date in sorted(spread.get('spread_pattern', {}).items(), 
                               key=lambda x: x[1]):
        days = spread['spread_velocity'][region]
        print(f"  {region:20} | {date} (+{days} days)")
    
    print("\nRegional Popularity:")
    for region, pop in sorted(spread.get('regional_popularity', {}).items(), 
                             key=lambda x: x[1], reverse=True):
        print(f"  {region:20} | {pop*100:.0f}%")
    
    # Calculate metrics
    diffusion_rate = model.calculate_diffusion_rate(spread)
    viral_coef = model.calculate_viral_coefficient(spread)
    
    print(f"\nDiffusion Rate: {diffusion_rate:.3f} regions/day")
    print(f"Viral Coefficient: {viral_coef:.2f}")
    
    # Predict next regions
    next_regions = model.predict_next_regions(spread)
    print(f"\nPredicted Next Regions: {', '.join(next_regions)}")
    
    # Platform comparison
    print("\n" + "="*60)
    print("PLATFORM COMPARISON")
    print("="*60)
    comparison = model.compare_platform_diffusion(test_posts, 'gass poll')
    for platform, data in comparison.items():
        print(f"\n{platform.upper()}:")
        print(f"  Regions: {data['regions_reached']}")
        print(f"  Diffusion Rate: {data['diffusion_rate']:.3f}")
        print(f"  Origin: {data['origin_region']}")


if __name__ == '__main__':
    main()
