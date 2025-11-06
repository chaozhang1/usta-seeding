# Deployment Checklist

## 📋 Pre-Deployment

- [x] requirements.txt created
- [x] render.yaml configured
- [x] .gitignore configured
- [x] README.md created

## 🔍 Verify Project Structure

```bash
# Check all required files exist
ls -la app.py requirements.txt render.yaml static/index.html

# Check ranking data exists
ls -lh ../tournament-ranking/data/*.json | wc -l
# Should show 8 files

# Check total size
du -sh ../tournament-ranking/data/
# Should be ~20-30MB
```

## 📦 Git Setup

### Initialize Git (if not already done)

```bash
cd /Users/chao/Projects-Person/tennis/seeding

# Initialize git
git init

# Add files
git add .

# Add ranking data (IMPORTANT!)
git add ../tournament-ranking/data/*.json

# Check what will be committed
git status

# Commit
git commit -m "Initial commit: USTA tournament seeding service"
```

### Connect to GitHub

```bash
# Create a new repository on GitHub (via web UI)
# Name: usta-seeding
# Description: Automated USTA tournament player seeding
# Visibility: Public or Private

# Add remote
git remote add origin https://github.com/YOUR_USERNAME/usta-seeding.git

# Push to GitHub
git push -u origin main
```

## 🚀 Deploy to Render

1. **Sign up:** Go to https://render.com and sign up (free)

2. **Create Web Service:**
   - Click "New +" button
   - Select "Web Service"
   - Connect GitHub repository
   
3. **Configure (Render auto-detects render.yaml):**
   - Service Name: `usta-seeding`
   - Build Command: (auto-filled from render.yaml)
   - Start Command: (auto-filled from render.yaml)
   - Click "Create Web Service"

4. **Wait for Deploy:**
   - Build takes ~5-10 minutes
   - Installing Playwright + Chromium is the longest step
   - Watch the logs for progress

5. **Test Your Service:**
   - URL will be: `https://usta-seeding.onrender.com`
   - Go to URL → paste tournament players URL → test seeding

## ⚠️ Common Issues

### Large Build Size
- Playwright + Chromium = ~300MB
- Ranking data = ~30MB
- Total deploy size = ~400MB
- This is normal for Playwright apps

### Slow First Request
- Free tier sleeps after 15 min inactivity
- First request wakes server (~30 seconds)
- Subsequent requests are fast (<1 second)

### Build Fails
- Check Render build logs
- Ensure Python 3.11 is set
- Verify all ranking files are committed

## 🎯 Post-Deployment

Test these features:
- [ ] Home page loads
- [ ] Paste tournament URL and click "Auto-Generate Seeding"
- [ ] Results show with player rankings
- [ ] Click "Re-crawl Players" to test force refresh
- [ ] Check /health endpoint: `https://usta-seeding.onrender.com/health`

## 📊 Monitor Usage

Render free tier limits:
- 750 hours/month
- Sleeps after 15 minutes idle
- Unlimited bandwidth

## 🔄 Updates

To deploy changes:
```bash
git add .
git commit -m "Description of changes"
git push origin main
```

Render auto-deploys on push to main branch.

