# Quick Start Guide

## 🚀 Getting Started in 5 Minutes

### Step 1: Setup Environment

```powershell
# Navigate to project
cd temporal-slang-tracker

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### Step 2: Configure API Keys

```powershell
# Copy environment template
copy .env.example .env

# Edit .env file with your credentials
# At minimum, add Twitter API keys
```

### Step 3: Test Individual Components

#### Test Regional Classifier
```powershell
python src\analysis\jabodetabek_classifier.py
```

#### Test Anomaly Detection
```powershell
python src\analysis\anomaly_detection.py
```

#### Test Lifecycle Prediction
```powershell
python src\analysis\lifecycle_prediction.py
```

### Step 4: Start API Server

```powershell
uvicorn src.api.main:app --reload
```

Visit: http://localhost:8000/docs for interactive API documentation

### Step 5: Run Scrapers (Requires API Keys)

```powershell
# Run all scrapers
python src\scrapers\main.py

# Or run individually
python src\scrapers\twitter.py
```

## 📊 Testing the API

### Get All Slang
```bash
curl http://localhost:8000/slang
```

### Get Hot Trends
```bash
curl http://localhost:8000/trends?trend_type=hot
```

### Get Regional Stats
```bash
curl http://localhost:8000/regions
```

### Predict Lifecycle
```bash
curl http://localhost:8000/predict/gass%20poll
```

## 🔧 Troubleshooting

### Import Errors
Make sure you're in the project root and virtual environment is activated:
```powershell
cd temporal-slang-tracker
.\venv\Scripts\activate
```

### Twitter API Errors
- Check your API keys in `.env`
- Ensure you have elevated access (not Essential)
- Twitter API v2 required

### Playwright Errors
```powershell
playwright install chromium
```

## 📦 What's Included

✅ **Data Collection**
- Twitter scraper with geo-filtering
- TikTok scraper for viral content
- Instagram scraper (basic)

✅ **Analysis**
- Regional classifier (9 Jabodetabek regions)
- Anomaly detection for new slang
- Lifecycle prediction with survival analysis

✅ **API**
- FastAPI backend with 8 endpoints
- Auto-generated docs at /docs
- Sample slang dictionary included

✅ **Automation**
- GitHub Actions workflow (every 6 hours)
- Auto-commit scraped data

✅ **Sample Data**
- 5 example slang terms
- GeoJSON for 9 Jabodetabek regions

## 🎯 Next Steps

1. **Add Real API Keys**: Get Twitter Developer access
2. **Run First Scrape**: Collect real data
3. **Train Models**: Use collected data for predictions
4. **Deploy API**: Use Vercel/Railway/Render
5. **Build Frontend**: Create visualization dashboard

## 🆘 Need Help?

- Check README.md for full documentation
- Review code comments in each module
- Open an issue on GitHub
