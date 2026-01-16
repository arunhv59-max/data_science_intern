#!/bin/bash
# Clinical Summary Generator - Setup Script
# This script sets up the environment and starts the application

set -e  # Exit on error

echo "🏥 Clinical Summary Generator - Setup"
echo "======================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Step 1: Check Python
echo -e "${BLUE}Step 1: Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"
echo ""

# Step 2: Create virtual environment if it doesn't exist
echo -e "${BLUE}Step 2: Setting up virtual environment...${NC}"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${GREEN}✓ Virtual environment already exists${NC}"
fi
source venv/bin/activate
echo ""

# Step 3: Install dependencies
echo -e "${BLUE}Step 3: Installing dependencies...${NC}"
echo "Installing packages from requirements.txt..."
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Step 4: Check for Gemini API key
echo -e "${BLUE}Step 4: Checking Gemini API key...${NC}"
if [ -z "$GEMINI_API_KEY" ]; then
    echo -e "${YELLOW}⚠ GEMINI_API_KEY not set${NC}"
    echo "To use Gemini LLM integration:"
    echo "  1. Get API key: https://makersuite.google.com/app/apikey"
    echo "  2. Set it: export GEMINI_API_KEY='your-api-key'"
    echo ""
    echo "App will use fallback rule-based summaries without API key."
else
    echo -e "${GREEN}✓ GEMINI_API_KEY is set${NC}"
fi
echo ""

# Step 5: Verify CSV files
echo -e "${BLUE}Step 5: Verifying data files...${NC}"
CSV_FILES=("diagnoses.csv" "medications.csv" "vitals.csv" "notes.csv" "wounds.csv" "oasis.csv")
for file in "${CSV_FILES[@]}"; do
    if [ -f "data/$file" ]; then
        echo -e "${GREEN}✓ data/$file${NC}"
    else
        echo -e "${YELLOW}⚠ data/$file not found${NC}"
    fi
done
echo ""

# Step 6: Display startup instructions
echo -e "${GREEN}======================================"
echo "✅ Setup Complete!"
echo "=====================================${NC}"
echo ""
echo -e "${BLUE}To start the application:${NC}"
echo ""
echo "Terminal 1 - Backend API:"
echo "  python main.py"
echo ""
echo "Terminal 2 - Frontend (in new terminal):"
echo "  streamlit run app.py"
echo ""
echo -e "${BLUE}Then open:${NC}"
echo "  🌐 Frontend: http://localhost:8501"
echo "  🔌 API Docs: http://localhost:8000/docs"
echo ""
echo -e "${BLUE}Available Patients: 1001, 1002${NC}"
echo ""
echo -e "${YELLOW}Need Help?${NC}"
echo "  📖 Quick Start: cat QUICKSTART.md"
echo "  📚 Full Docs: cat PROJECT_README.md"
echo "  ℹ️  Summary: cat IMPLEMENTATION_SUMMARY.md"
echo ""
