#!/bin/bash
set -e

echo "🚀 USTA Seeding Service - Deployment Helper"
echo "=========================================="
echo

# Check if git is initialized
if [ ! -d .git ]; then
    echo "📦 Initializing Git repository..."
    git init
    echo "✅ Git initialized"
else
    echo "✅ Git repository already exists"
fi

# Show current status
echo
echo "📋 Current Git Status:"
git status --short

# Stage all files
echo
echo "📁 Staging files for commit..."
git add .
git add -f ../tournament-ranking/data/*.json 2>/dev/null || echo "Note: Ranking data may already be staged"

# Show what will be committed
echo
echo "📝 Files to be committed:"
git status --short

# Confirm
echo
read -p "Do you want to commit these files? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    git commit -m "Initial commit: USTA tournament seeding service

Features:
- Auto-scrape USTA tournament players
- Match with 52K+ ranking records
- Generate seeding with cache
- Separate boys/girls seeding
    " || echo "Note: May already be committed"
    
    echo
    echo "✅ Files committed!"
    echo
    echo "📤 Next Steps:"
    echo "1. Create a GitHub repository: https://github.com/new"
    echo "   Name: usta-seeding"
    echo "   Description: Automated USTA tournament player seeding"
    echo
    echo "2. Add remote and push:"
    echo "   git remote add origin https://github.com/YOUR_USERNAME/usta-seeding.git"
    echo "   git branch -M main"
    echo "   git push -u origin main"
    echo
    echo "3. Deploy on Render:"
    echo "   - Go to https://render.com"
    echo "   - New + → Web Service"
    echo "   - Connect GitHub repo"
    echo "   - Click 'Create Web Service'"
    echo
else
    echo "❌ Commit cancelled"
fi

