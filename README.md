# USTA Tournament Seeding Service

Automated tournament player seeding based on USTA rankings.

## Features

- 🎾 Automatic player extraction from USTA tournament pages
- 📊 Matches players with USTA national rankings database
- 🏆 Generates seeding lists following USTA criteria
- ⚡ Fast cached responses for repeat requests
- 👥 Separate boys and girls seeding (both start from #1)

## Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Run the server
python app.py
```

Access at http://localhost:8000

## Deployment to Render.com

### Prerequisites
- GitHub account
- Render.com account (free)

### Steps

1. **Push to GitHub:**
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/usta-seeding.git
git push -u origin main
```

2. **Deploy on Render:**
- Go to [render.com](https://render.com)
- Click "New +" → "Web Service"
- Connect your GitHub repository
- Render will auto-detect `render.yaml`
- Click "Create Web Service"
- Wait 5-10 minutes for build

3. **Access your app:**
- URL: `https://usta-seeding.onrender.com`

### Important Notes

- Free tier sleeps after 15 minutes of inactivity
- First request after sleep takes ~30 seconds to wake up
- Includes 52,000+ USTA ranking records
- Playwright Chromium is ~300MB (auto-installed on deploy)

## Usage

1. Go to tournament players page on playtennis.usta.com
2. Copy the URL (must be the `/players/` page, not `/overview/`)
3. Paste into the web interface
4. Click "Auto-Generate Seeding"
5. Results show immediately with player rankings

## Data Files

Ranking data is stored in `../tournament-ranking/data/`:
- Boys 12U, 14U, 16U
- Girls 12U, 14U, 16U
- Total: 52,792 players

## Tech Stack

- FastAPI - Web framework
- Playwright - Browser automation
- Pydantic - Data validation
- Python 3.11+

## License

MIT
