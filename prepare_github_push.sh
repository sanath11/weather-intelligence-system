#!/bin/bash
# Weather Intelligence System - GitHub Push Helper
# This script creates a monorepo structure and prepares it for GitHub

set -e  # Exit on error

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     Weather Intelligence System - GitHub Push Helper         ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Variables
MONOREPO_DIR=~/weather-intelligence-system
MCP_SOURCE=/Workspace/Users/sanath.sanath.11@gmail.com/weather-intelligence-system

echo "Step 1: Creating monorepo directory..."
mkdir -p "$MONOREPO_DIR"
cd "$MONOREPO_DIR"

echo "Step 2: Copying MCP server and dashboard..."
cp -r "$MCP_SOURCE/mcp_server" .
cp -r "$MCP_SOURCE/dashboard" .
cp "$MCP_SOURCE/README.md" .
cp "$MCP_SOURCE/.gitignore" .

echo "Step 3: Copying agent code..."
cp -r "$AGENT_SOURCE" ./agent

echo "Step 4: Cleaning up unnecessary files..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "queries.jsonl" -delete 2>/dev/null || true

echo ""
echo "✅ Monorepo structure created at: $MONOREPO_DIR"
echo ""
echo "Directory structure:"
tree -L 2 -I '__pycache__|*.pyc' || find . -maxdepth 2 -type f -o -type d | sort

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Next Steps:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Initialize git:"
echo "   cd $MONOREPO_DIR"
echo "   git init"
echo "   git add ."
echo '   git commit -m "Initial commit: Weather Intelligence System"'
echo ""
echo "2. Create GitHub repo:"
echo "   Go to: https://github.com/new"
echo "   Name: weather-intelligence-system"
echo "   DO NOT initialize with README"
echo ""
echo "3. Push to GitHub:"
echo "   git branch -M main"
echo "   git remote add origin https://github.com/YOUR_USERNAME/weather-intelligence-system.git"
echo "   git push -u origin main"
echo ""
