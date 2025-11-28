"""
Anomaly Detection for Slang Identification
Uses Isolation Forest to detect sudden frequency spikes indicating new slang
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from collections import Counter
from typing import List, Dict
import re


class SlangAnomalyDetector:
    def __init__(self, contamination=0.1):
        """
        Initialize anomaly detector
        
        Args:
            contamination: Expected proportion of outliers (potential slang)
        """
        self.model = IsolationForest(contamination=contamination, random_state=42)
        self.stopwords = self._load_stopwords()

    def _load_stopwords(self) -> set:
        """Load Indonesian stopwords"""
        # Basic Indonesian stopwords
        stopwords = {
            'yang', 'dan', 'di', 'ke', 'dari', 'ini', 'itu', 'dengan', 'untuk',
            'pada', 'adalah', 'ada', 'akan', 'atau', 'oleh', 'aja', 'nih', 'sih',
            'ya', 'yg', 'gt', 'lg', 'sm', 'tp', 'nya', 'ku', 'mu', 'kamu'
        }
        return stopwords

    def extract_words(self, posts: List[Dict]) -> List[str]:
        """Extract all words from posts"""
        all_words = []
        
        for post in posts:
            text = post.get('text', '').lower()
            # Remove URLs, mentions, hashtags
            text = re.sub(r'http\S+|www.\S+', '', text)
            text = re.sub(r'@\w+', '', text)
            text = re.sub(r'#\w+', '', text)
            # Remove punctuation and split
            words = re.findall(r'\b[a-z]+\b', text)
            all_words.extend(words)
        
        return all_words

    def calculate_word_features(self, words: List[str]) -> pd.DataFrame:
        """
        Calculate features for each word for anomaly detection
        
        Features:
        - Frequency: How often the word appears
        - Uniqueness: Inverse document frequency
        - Avg engagement: Average engagement of posts containing the word
        """
        word_freq = Counter(words)
        
        # Create feature dataframe
        data = []
        for word, freq in word_freq.items():
            if word not in self.stopwords and len(word) > 2 and freq > 5:
                data.append({
                    'word': word,
                    'frequency': freq,
                    'log_frequency': np.log1p(freq),
                    'uniqueness': 1 / freq  # Simple IDF approximation
                })
        
        df = pd.DataFrame(data)
        return df

    def detect_slang_candidates(self, posts: List[Dict], threshold=-0.5) -> List[Dict]:
        """
        Detect potential slang words using anomaly detection
        
        Args:
            posts: List of post dictionaries
            threshold: Anomaly score threshold (lower = more anomalous)
        
        Returns:
            List of potential slang words with scores
        """
        # Extract words
        words = self.extract_words(posts)
        
        if len(words) < 10:
            print("Not enough data for anomaly detection")
            return []
        
        # Calculate features
        df = self.calculate_word_features(words)
        
        if len(df) == 0:
            print("No candidate words found")
            return []
        
        # Prepare features for model
        feature_cols = ['log_frequency', 'uniqueness']
        X = df[feature_cols].values
        
        # Fit model and predict
        df['anomaly_score'] = self.model.fit_predict(X)
        df['anomaly_probability'] = self.model.score_samples(X)
        
        # Filter anomalies (potential slang)
        slang_candidates = df[df['anomaly_probability'] < threshold].copy()
        slang_candidates = slang_candidates.sort_values('frequency', ascending=False)
        
        # Convert to dict
        results = slang_candidates[['word', 'frequency', 'anomaly_probability']].to_dict('records')
        
        print(f"Found {len(results)} potential slang candidates")
        return results

    def track_word_frequency_over_time(self, posts: List[Dict], word: str) -> pd.DataFrame:
        """
        Track frequency of a specific word over time
        
        Args:
            posts: List of posts with timestamps
            word: Word to track
        
        Returns:
            DataFrame with daily frequency counts
        """
        word = word.lower()
        
        # Extract posts containing the word
        word_posts = []
        for post in posts:
            text = post.get('text', '').lower()
            if word in text:
                word_posts.append(post)
        
        # Create time series
        timestamps = []
        for post in word_posts:
            # Handle different timestamp formats
            ts = post.get('created_at') or post.get('scraped_at')
            if ts:
                timestamps.append(pd.to_datetime(ts))
        
        if not timestamps:
            return pd.DataFrame()
        
        # Group by date
        df = pd.DataFrame({'date': timestamps})
        df['count'] = 1
        daily_freq = df.groupby(df['date'].dt.date).count().reset_index()
        daily_freq.columns = ['date', 'frequency']
        
        return daily_freq


def main():
    """Test anomaly detection"""
    # Sample posts with potential slang
    test_posts = [
        {'text': 'Bocil kematian lagi trending nih di TikTok', 'created_at': '2024-11-20'},
        {'text': 'Gua bocil kematian banget kemarin', 'created_at': '2024-11-20'},
        {'text': 'Jangan bocil kematian deh kamu', 'created_at': '2024-11-21'},
        {'text': 'Yang lagi makan siang nih', 'created_at': '2024-11-20'},
        {'text': 'Hari ini cuaca panas banget', 'created_at': '2024-11-20'},
        {'text': 'Asikk bisa nongkrong lagi', 'created_at': '2024-11-21'},
    ] * 5  # Duplicate to get more data
    
    detector = SlangAnomalyDetector(contamination=0.2)
    slang_candidates = detector.detect_slang_candidates(test_posts)
    
    print("\nPotential Slang Candidates:")
    print("-" * 60)
    for candidate in slang_candidates[:10]:
        print(f"{candidate['word']:20} | Freq: {candidate['frequency']:4} | Score: {candidate['anomaly_probability']:.3f}")


if __name__ == '__main__':
    main()
