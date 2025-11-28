"""
FastAPI Backend for Temporal Slang Tracker
Provides REST API endpoints for slang dictionary, trends, and predictions
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import json
from pathlib import Path

# Initialize FastAPI app
app = FastAPI(
    title="Temporal Slang Evolution Tracker API",
    description="Real-Time Indonesian Slang Dictionary with Lifecycle Prediction for Jabodetabek",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class SlangTerm(BaseModel):
    term: str
    meaning: Optional[str] = None
    first_seen: str
    peak_date: Optional[str] = None
    predicted_obsolete: Optional[str] = None
    platforms: List[str]
    origin_region: Optional[str] = None
    lifecycle_stage: str
    frequency: int
    engagement: int


class RegionalStats(BaseModel):
    region: str
    slang_count: int
    avg_engagement: float
    top_terms: List[str]


class TrendPrediction(BaseModel):
    term: str
    trend: str  # "rising", "hot", "dying"
    confidence: float
    predicted_peak_days: Optional[int] = None


# Mock data loader (replace with database in production)
def load_slang_dictionary() -> List[Dict]:
    """Load slang dictionary from file"""
    dict_path = Path("data/dictionary/slang_dict.json")
    if dict_path.exists():
        with open(dict_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


# API Endpoints

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Temporal Slang Evolution Tracker API",
        "version": "0.1.0",
        "description": "Track Indonesian slang across Jabodetabek region",
        "endpoints": {
            "/slang": "Get all slang terms",
            "/slang/{term}": "Get specific slang term",
            "/trends": "Get trending slang",
            "/regions": "Get regional statistics",
            "/predict": "Get lifecycle predictions"
        }
    }


@app.get("/slang", response_model=List[SlangTerm])
async def get_all_slang(
    platform: Optional[str] = Query(None, description="Filter by platform"),
    region: Optional[str] = Query(None, description="Filter by region"),
    stage: Optional[str] = Query(None, description="Filter by lifecycle stage"),
    limit: int = Query(100, ge=1, le=500)
):
    """Get all slang terms with optional filters"""
    slang_dict = load_slang_dictionary()
    
    # Apply filters
    if platform:
        slang_dict = [s for s in slang_dict if platform in s.get('platforms', [])]
    
    if region:
        slang_dict = [s for s in slang_dict if s.get('origin_region') == region]
    
    if stage:
        slang_dict = [s for s in slang_dict if s.get('lifecycle_stage') == stage]
    
    return slang_dict[:limit]


@app.get("/slang/{term}", response_model=SlangTerm)
async def get_slang_term(term: str):
    """Get detailed information about a specific slang term"""
    slang_dict = load_slang_dictionary()
    
    # Find term
    for slang in slang_dict:
        if slang.get('term', '').lower() == term.lower():
            return slang
    
    raise HTTPException(status_code=404, detail=f"Slang term '{term}' not found")


@app.get("/trends", response_model=List[TrendPrediction])
async def get_trends(
    trend_type: Optional[str] = Query("hot", description="Type: 'hot', 'rising', or 'dying'"),
    limit: int = Query(20, ge=1, le=100)
):
    """Get trending slang predictions"""
    slang_dict = load_slang_dictionary()
    
    # Filter by lifecycle stage
    stage_map = {
        "hot": "peak",
        "rising": "growth",
        "dying": "decline"
    }
    
    target_stage = stage_map.get(trend_type, "peak")
    trending = [s for s in slang_dict if s.get('lifecycle_stage') == target_stage]
    
    # Sort by engagement
    trending.sort(key=lambda x: x.get('engagement', 0), reverse=True)
    
    # Convert to TrendPrediction format
    predictions = []
    for slang in trending[:limit]:
        predictions.append({
            "term": slang['term'],
            "trend": trend_type,
            "confidence": 0.75,  # Placeholder
            "predicted_peak_days": slang.get('predicted_peak_days')
        })
    
    return predictions


@app.get("/regions", response_model=List[RegionalStats])
async def get_regional_stats():
    """Get statistics by Jabodetabek region"""
    slang_dict = load_slang_dictionary()
    
    regions = [
        'jakarta_pusat', 'jakarta_selatan', 'jakarta_barat',
        'jakarta_utara', 'jakarta_timur', 'bogor', 'depok',
        'tangerang', 'bekasi'
    ]
    
    stats = []
    for region in regions:
        region_slang = [s for s in slang_dict if s.get('origin_region') == region]
        
        if region_slang:
            avg_eng = sum(s.get('engagement', 0) for s in region_slang) / len(region_slang)
            top_terms = sorted(region_slang, key=lambda x: x.get('frequency', 0), reverse=True)[:5]
            
            stats.append({
                "region": region,
                "slang_count": len(region_slang),
                "avg_engagement": round(avg_eng, 2),
                "top_terms": [t['term'] for t in top_terms]
            })
    
    return stats


@app.get("/predict/{term}")
async def predict_lifecycle(term: str):
    """Predict lifecycle for a slang term"""
    slang_dict = load_slang_dictionary()
    
    # Find term
    for slang in slang_dict:
        if slang.get('term', '').lower() == term.lower():
            return {
                "term": term,
                "peak_date": slang.get('peak_date'),
                "predicted_obsolete": slang.get('predicted_obsolete'),
                "current_stage": slang.get('lifecycle_stage'),
                "confidence": "medium",
                "days_until_peak": None,  # Calculate based on current date
                "survival_probability": {
                    "30_days": 0.85,
                    "60_days": 0.60,
                    "90_days": 0.35
                }
            }
    
    raise HTTPException(status_code=404, detail=f"Slang term '{term}' not found")


@app.get("/stats")
async def get_overall_stats():
    """Get overall system statistics"""
    slang_dict = load_slang_dictionary()
    
    platforms = {}
    for slang in slang_dict:
        for platform in slang.get('platforms', []):
            platforms[platform] = platforms.get(platform, 0) + 1
    
    return {
        "total_slang_terms": len(slang_dict),
        "by_platform": platforms,
        "last_updated": datetime.now().isoformat(),
        "coverage_regions": 9,
        "active_terms": len([s for s in slang_dict if s.get('lifecycle_stage') != 'obsolete'])
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
