#!/bin/bash
set -e

echo "🚀 GitHub Repository Setup"
echo "=========================="
echo

# Check if already logged in
if gh auth status &>/dev/null; then
    echo "✅ Already logged in to GitHub"
else
    echo "🔐 Need to login to GitHub..."
    echo "Run: gh auth login"
    echo "Then run this script again"
    exit 1
fi

# Initialize git if needed
if [ ! -d .git ]; then
    echo "📦 Initializing Git..."
    git init
else
    echo "✅ Git already initialized"
fi

# Stage files
echo
echo "📁 Staging files..."
git add .
git add -f ../tournament-ranking/data/*.json 2>/dev/null || true

# Show status
echo
echo "📋 Files to commit:"
git status --short | head -20
echo

# Commit
git commit -m "Initial commit: USTA tournament seeding service

Features:
- Auto-scrape USTA tournament players
- Match with 52K+ ranking records  
- Generate seeding with cache
- Separate boys/girls seeding
" 2>/dev/null && echo "✅ Committed" || echo "ℹ️ Already committed"

# Create GitHub repo and push
echo
echo "🌐 Creating GitHub repository and pushing..."
gh repo create usta-seeding \
    --public \
    --source=. \
    --description="Automated USTA tournament player seeding with 52K+ rankings" \
    --push

echo
echo "✅ Done! Repository created and pushed to GitHub"
echo
echo "📍 Next: Deploy on Render"
echo "   1. Go to https://render.com"
echo "   2. Click 'New +' → 'Web Service'"
echo "   3. Connect your GitHub repository"
echo "   4. Click 'Create Web Service'"
echo

