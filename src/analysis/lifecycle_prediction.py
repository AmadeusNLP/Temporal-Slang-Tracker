"""
Lifecycle Prediction Model
Uses survival analysis to predict slang peak and obsolescence
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from lifelines import CoxPHFitter, KaplanMeierFitter
from typing import Dict, List, Optional


class LifecyclePredictor:
    def __init__(self):
        """Initialize lifecycle prediction models"""
        self.cox_model = CoxPHFitter()
        self.km_fitter = KaplanMeierFitter()
        self.is_fitted = False

    def prepare_data(self, slang_history: List[Dict]) -> pd.DataFrame:
        """
        Prepare slang history data for survival analysis
        
        Args:
            slang_history: List of dicts with slang tracking data
                Each dict should have: term, first_seen, daily_frequencies, platform, region
        
        Returns:
            DataFrame ready for survival analysis
        """
        data = []
        
        for slang in slang_history:
            term = slang['term']
            first_seen = pd.to_datetime(slang['first_seen'])
            frequencies = slang.get('daily_frequencies', [])
            
            if len(frequencies) < 3:
                continue  # Need minimum data
            
            # Calculate features
            peak_freq = max(frequencies)
            peak_day = frequencies.index(peak_freq)
            days_since_first = len(frequencies)
            
            # Detect if slang is "dead" (frequency dropped to near zero)
            recent_freq = np.mean(frequencies[-7:]) if len(frequencies) >= 7 else frequencies[-1]
            is_obsolete = recent_freq < (peak_freq * 0.1)  # Less than 10% of peak
            
            # Platform features
            platform = slang.get('platform', 'unknown')
            is_tiktok = 1 if platform == 'tiktok' else 0
            is_instagram = 1 if platform == 'instagram' else 0
            
            # Regional features
            region = slang.get('region', 'unknown')
            is_jaksel = 1 if region == 'jakarta_selatan' else 0
            
            # Calculate growth rate (first week)
            growth_rate = frequencies[min(6, len(frequencies)-1)] / (frequencies[0] + 1)
            
            data.append({
                'term': term,
                'duration': days_since_first,
                'event': 1 if is_obsolete else 0,  # 1 = obsolete, 0 = still active
                'peak_frequency': peak_freq,
                'days_to_peak': peak_day,
                'growth_rate': growth_rate,
                'is_tiktok': is_tiktok,
                'is_instagram': is_instagram,
                'is_jaksel': is_jaksel,
                'avg_engagement': slang.get('avg_engagement', 0)
            })
        
        return pd.DataFrame(data)

    def fit(self, training_data: pd.DataFrame):
        """
        Fit Cox Proportional Hazards model
        
        Args:
            training_data: DataFrame from prepare_data()
        """
        if len(training_data) < 10:
            print("Warning: Not enough data for reliable fitting")
            return
        
        # Features for Cox model
        feature_cols = [
            'peak_frequency', 'days_to_peak', 'growth_rate',
            'is_tiktok', 'is_instagram', 'is_jaksel', 'avg_engagement'
        ]
        
        model_data = training_data[feature_cols + ['duration', 'event']].copy()
        
        # Fit Cox model
        self.cox_model.fit(model_data, duration_col='duration', event_col='event')
        self.is_fitted = True
        
        print("Model fitted successfully")
        print("\nFeature Coefficients:")
        print(self.cox_model.summary[['coef', 'exp(coef)', 'p']])

    def predict_lifecycle(self, slang_data: Dict) -> Dict:
        """
        Predict lifecycle for a slang term
        
        Args:
            slang_data: Dict with slang features
        
        Returns:
            Dict with predictions
        """
        if not self.is_fitted:
            return {
                'predicted_peak_days': None,
                'predicted_lifespan_days': None,
                'confidence': 'low',
                'error': 'Model not fitted'
            }
        
        # Extract features
        features = pd.DataFrame([{
            'peak_frequency': slang_data.get('peak_frequency', 100),
            'days_to_peak': slang_data.get('days_to_peak', 7),
            'growth_rate': slang_data.get('growth_rate', 2.0),
            'is_tiktok': 1 if slang_data.get('platform') == 'tiktok' else 0,
            'is_instagram': 1 if slang_data.get('platform') == 'instagram' else 0,
            'is_jaksel': 1 if slang_data.get('region') == 'jakarta_selatan' else 0,
            'avg_engagement': slang_data.get('avg_engagement', 500)
        }])
        
        # Predict survival function
        survival_func = self.cox_model.predict_survival_function(features)
        
        # Find median survival time (when 50% probability of obsolescence)
        median_survival = survival_func.quantile(0.5).iloc[0]
        
        # Predict peak (rough heuristic: 20-30% into lifecycle)
        predicted_peak = median_survival * 0.25
        
        return {
            'predicted_peak_days': int(predicted_peak),
            'predicted_lifespan_days': int(median_survival),
            'survival_probability_30d': float(survival_func[30].iloc[0]) if 30 in survival_func.index else None,
            'survival_probability_60d': float(survival_func[60].iloc[0]) if 60 in survival_func.index else None,
            'survival_probability_90d': float(survival_func[90].iloc[0]) if 90 in survival_func.index else None,
            'confidence': 'medium'
        }

    def predict_peak_date(self, first_seen: str, predicted_peak_days: int) -> str:
        """Calculate predicted peak date"""
        first_seen_dt = pd.to_datetime(first_seen)
        peak_date = first_seen_dt + timedelta(days=predicted_peak_days)
        return peak_date.strftime('%Y-%m-%d')

    def predict_obsolete_date(self, first_seen: str, predicted_lifespan_days: int) -> str:
        """Calculate predicted obsolescence date"""
        first_seen_dt = pd.to_datetime(first_seen)
        obsolete_date = first_seen_dt + timedelta(days=predicted_lifespan_days)
        return obsolete_date.strftime('%Y-%m-%d')


def main():
    """Test lifecycle prediction"""
    # Sample training data
    training_slang = [
        {
            'term': 'slay',
            'first_seen': '2024-01-01',
            'daily_frequencies': [10, 20, 50, 80, 100, 90, 70, 50, 30, 20, 10, 5, 3],
            'platform': 'tiktok',
            'region': 'jakarta_selatan',
            'avg_engagement': 500
        },
        {
            'term': 'gaskeun',
            'first_seen': '2024-02-01',
            'daily_frequencies': [5, 15, 30, 60, 90, 110, 100, 80, 60, 40, 30, 20, 15, 10],
            'platform': 'instagram',
            'region': 'jakarta_pusat',
            'avg_engagement': 300
        },
    ] * 5  # Duplicate for more data
    
    predictor = LifecyclePredictor()
    
    # Prepare and fit
    df = predictor.prepare_data(training_slang)
    print(f"Training data shape: {df.shape}")
    print(df.head())
    
    if len(df) >= 10:
        predictor.fit(df)
        
        # Test prediction
        new_slang = {
            'platform': 'tiktok',
            'region': 'jakarta_selatan',
            'peak_frequency': 120,
            'days_to_peak': 5,
            'growth_rate': 3.0,
            'avg_engagement': 600
        }
        
        prediction = predictor.predict_lifecycle(new_slang)
        print("\nLifecycle Prediction:")
        print(f"  Predicted peak: {prediction['predicted_peak_days']} days")
        print(f"  Predicted lifespan: {prediction['predicted_lifespan_days']} days")
        print(f"  30-day survival: {prediction.get('survival_probability_30d', 'N/A')}")


if __name__ == '__main__':
    main()
