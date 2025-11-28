# 🚀 Deployment Guide

Complete guide for deploying the Temporal Slang Evolution Tracker.

## Architecture Overview

```
GitHub Repository (Data + Scraper)
         ↓
GitHub Actions (Every 6 hours)
         ↓
Backend API (Railway/Render)
         ↓
Frontend (Vercel)
```

## 1. Backend Deployment (Railway)

### Option A: Railway (Recommended)

1. **Sign up**: https://railway.app
2. **Create New Project** → Deploy from GitHub
3. **Select Repository**: temporal-slang-tracker
4. **Add Environment Variables**:
   ```
   TWITTER_API_KEY=...
   TWITTER_API_SECRET=...
   TWITTER_ACCESS_TOKEN=...
   TWITTER_ACCESS_SECRET=...
   TWITTER_BEARER_TOKEN=...
   SUPABASE_URL=...
   SUPABASE_KEY=...
   ```
5. **Set Start Command**: `uvicorn src.api.main:app --host 0.0.0.0 --port $PORT`
6. **Deploy**: Railway will auto-deploy

### Option B: Render

1. **Sign up**: https://render.com
2. **New Web Service** → Connect GitHub
3. **Build Command**: `pip install -r requirements.txt`
4. **Start Command**: `uvicorn src.api.main:app --host 0.0.0.0 --port $PORT`
5. **Add Environment Variables** (same as above)

## 2. Frontend Deployment (Vercel)

1. **Sign up**: https://vercel.com
2. **Import Project** from GitHub
3. **Framework Preset**: Next.js
4. **Root Directory**: `frontend`
5. **Environment Variables**:
   ```
   NEXT_PUBLIC_API_URL=https://your-backend.railway.app
   ```
6. **Deploy**: Vercel will auto-build

## 3. GitHub Actions Setup

Already configured in `.github/workflows/scrape-slang.yml`

### Add Secrets to GitHub:

1. Go to **Repository Settings** → **Secrets and variables** → **Actions**
2. Add these secrets:
   - `TWITTER_API_KEY`
   - `TWITTER_API_SECRET`
   - `TWITTER_ACCESS_TOKEN`
   - `TWITTER_ACCESS_SECRET`
   - `TWITTER_BEARER_TOKEN`
   - `SUPABASE_URL` (optional)
   - `SUPABASE_KEY` (optional)

### Manual Trigger:
- Go to **Actions** tab
- Select "Scrape Jabodetabek Slang"
- Click **Run workflow**

## 4. Database Setup (Optional - Supabase)

1. **Sign up**: https://supabase.com
2. **Create New Project**
3. **Create Tables**:

```sql
-- Slang terms table
CREATE TABLE slang_terms (
  id SERIAL PRIMARY KEY,
  term TEXT NOT NULL,
  meaning TEXT,
  first_seen TIMESTAMP,
  peak_date TIMESTAMP,
  predicted_obsolete TIMESTAMP,
  origin_region TEXT,
  lifecycle_stage TEXT,
  frequency INTEGER,
  engagement INTEGER,
  platforms TEXT[],
  created_at TIMESTAMP DEFAULT NOW()
);

-- Regional stats table
CREATE TABLE regional_stats (
  id SERIAL PRIMARY KEY,
  region TEXT NOT NULL,
  slang_count INTEGER,
  avg_engagement FLOAT,
  updated_at TIMESTAMP DEFAULT NOW()
);
```

4. **Get API Credentials**:
   - Project Settings → API
   - Copy URL and `anon/public` key

## 5. Custom Domain (Optional)

### Backend (Railway):
- Settings → Networking → Custom Domain
- Add: `api.yourslangtracker.com`

### Frontend (Vercel):
- Project Settings → Domains
- Add: `yourslangtracker.com`

## 6. Monitoring & Logs

### Railway/Render:
- Built-in logs in dashboard
- Set up alerts for failures

### Vercel:
- Analytics tab for frontend metrics
- Error tracking in dashboard

### GitHub Actions:
- Check Actions tab for scraper status
- Email notifications for failures

## 7. Cost Estimate

| Service | Free Tier | Paid (if needed) |
|---------|-----------|------------------|
| Railway | $5 credit/month | $5-20/month |
| Render | Free (limited) | $7/month |
| Vercel | Free (hobby) | $20/month (pro) |
| Supabase | 500MB free | $25/month |
| GitHub Actions | 2000 min/month free | Rarely exceeded |
| **Total** | **FREE** | **~$30-50/month** |

## 8. Production Checklist

### Before Launch:
- [ ] API keys added to all platforms
- [ ] GitHub Actions secrets configured
- [ ] Database tables created (if using Supabase)
- [ ] Frontend `NEXT_PUBLIC_API_URL` set correctly
- [ ] CORS configured in backend for frontend domain
- [ ] Test scraper manually once
- [ ] Verify API endpoints work

### After Launch:
- [ ] Monitor first automated scrape
- [ ] Check data is being saved
- [ ] Test all frontend pages
- [ ] Set up error notifications
- [ ] Document API for users

## 9. Troubleshooting

### Scraper Not Running:
- Check GitHub Actions logs
- Verify Twitter API keys are valid
- Check rate limits

### Frontend Can't Connect to Backend:
- Verify CORS settings in `src/api/main.py`
- Check `NEXT_PUBLIC_API_URL` is correct
- Ensure backend is deployed and running

### No Data Showing:
- Run scraper manually first
- Check `data/dictionary/slang_dict.json` exists
- Verify API returns data: `curl https://your-api.railway.app/slang`

## 10. Scaling

### High Traffic:
- Railway: Increase RAM/CPU
- Vercel: Automatically scales
- Add caching layer (Redis)

### More Data:
- Move from JSON to PostgreSQL (Supabase)
- Implement pagination in API
- Add search indexes

## Support

- Backend issues: Check Railway/Render logs
- Frontend issues: Check Vercel deployment logs
- Scraper issues: Check GitHub Actions logs
- API issues: Test endpoints at `/docs`

---

**Ready to deploy? Start with the backend, then frontend, then enable GitHub Actions!** 🚀
