#!/bin/bash
# LeanCache Installer

set -e

echo "🔧 Installing LeanCache..."

# Detect Python
if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    echo "❌ Python not found. Please install Python 3.8+"
    exit 1
fi

echo "✓ Found Python: $($PYTHON --version)"

# Create cache directory
CACHE_DIR="$HOME/.openclaw/cache"
mkdir -p "$CACHE_DIR"
echo "✓ Created cache directory: $CACHE_DIR"

# Check for OpenRouter key
if [ -z "$OPENROUTER_API_KEY" ]; then
    echo ""
    echo "⚠️  WARNING: OPENROUTER_API_KEY not set"
    echo "   Set it with: export OPENROUTER_API_KEY=your_key_here"
    echo ""
fi

# Install Python deps
echo "📦 Installing dependencies..."
$PYTHON -m pip install requests -q

echo "✓ Dependencies installed"

# Make leancache available
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Add to PATH if not already
if ! echo "$PATH" | grep -q "$SCRIPT_DIR"; then
    echo ""
    echo "Add this to your shell config (.zshrc, .bashrc):"
    echo "  export PATH=\"$SCRIPT_DIR:\$PATH\""
    echo ""
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 LeanCache installed!"
echo ""
echo "Usage:"
echo "  python -m leancache report        # Show daily report"
echo "  python -m leancache report -d 7   # Last 7 days"
echo "  python -m leancache clear         # Clear all cache"
echo "  python -m leancache stats         # Quick stats"
echo ""
echo "In Python:"
echo "  from leancache import CacheManager"
echo "  from leancache.wrapper import CachedLLMClient"
echo ""
echo "Cache location: $CACHE_DIR"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
