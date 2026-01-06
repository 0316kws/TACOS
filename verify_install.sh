#!/bin/bash

# TACOS Installation Verification Script
# Run this on Raspberry Pi after setup_rpi.sh to verify everything is working

echo "=========================================="
echo "TACOS Installation Verification"
echo "=========================================="
echo ""

ERRORS=0
WARNINGS=0

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check OS
echo "Checking OS..."
if grep -q "Raspberry Pi OS" /etc/os-release 2>/dev/null; then
    echo -e "${GREEN}✓${NC} Raspberry Pi OS detected"
else
    echo -e "${YELLOW}⚠${NC} Not Raspberry Pi OS (but may still work)"
    ((WARNINGS++))
fi

echo ""
echo "Checking Python environment..."

# Check Python
if command -v python3 &> /dev/null; then
    PY_VER=$(python3 --version 2>&1 | cut -d' ' -f2)
    echo -e "${GREEN}✓${NC} Python 3 installed ($PY_VER)"
else
    echo -e "${RED}✗${NC} Python 3 not found"
    ((ERRORS++))
fi

# Check virtual environment
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
if [ -d "$SCRIPT_DIR/venv" ]; then
    echo -e "${GREEN}✓${NC} Virtual environment exists"
else
    echo -e "${RED}✗${NC} Virtual environment not found"
    ((ERRORS++))
fi

# Activate venv and check packages
if [ -d "$SCRIPT_DIR/venv" ]; then
    source "$SCRIPT_DIR/venv/bin/activate"
    
    echo ""
    echo "Checking Python packages..."
    
    # Check each requirement
    PACKAGES=(
        "readchar"
        "psutil"
        "llama_cpp"
        "PyPDF2"
    )
    
    for pkg in "${PACKAGES[@]}"; do
        if python3 -c "import $pkg" 2>/dev/null; then
            echo -e "${GREEN}✓${NC} $pkg installed"
        else
            echo -e "${RED}✗${NC} $pkg NOT installed"
            ((ERRORS++))
        fi
    done
    
    # Check optional packages
    OPTIONAL_PACKAGES=(
        "mgrs:MGRS (for GPS coordinates)"
        "gps:gpsd (for GPS daemon)"
        "serial:pyserial (for GPS serial)"
        "pynmea2:pynmea2 (for NMEA parsing)"
    )
    
    echo ""
    echo "Checking optional packages..."
    for pkg_info in "${OPTIONAL_PACKAGES[@]}"; do
        IFS=':' read -r pkg desc <<< "$pkg_info"
        if python3 -c "import $pkg" 2>/dev/null; then
            echo -e "${GREEN}✓${NC} $pkg installed ($desc)"
        else
            echo -e "${YELLOW}⚠${NC} $pkg not found ($desc) - optional"
            ((WARNINGS++))
        fi
    done
fi

echo ""
echo "Checking system tools..."

# Check mupdf
if command -v mupdf &> /dev/null; then
    echo -e "${GREEN}✓${NC} mupdf installed"
else
    echo -e "${YELLOW}⚠${NC} mupdf not found (needed for PDF viewing)"
    ((WARNINGS++))
fi

# Check gpxsee
if command -v gpxsee &> /dev/null; then
    echo -e "${GREEN}✓${NC} gpxsee installed"
else
    echo -e "${YELLOW}⚠${NC} gpxsee not found (needed for map viewing)"
    ((WARNINGS++))
fi

# Check gpsd
if command -v gpsd &> /dev/null; then
    echo -e "${GREEN}✓${NC} gpsd installed"
else
    echo -e "${YELLOW}⚠${NC} gpsd not found (needed for GPS)"
    ((WARNINGS++))
fi

echo ""
echo "Checking TACOS structure..."

# Check main files
TACOS_FILES=(
    "TACOSv2v5.py"
    "requirements.txt"
    "setup_rpi.sh"
    "README.md"
)

for file in "${TACOS_FILES[@]}"; do
    if [ -f "$SCRIPT_DIR/$file" ]; then
        echo -e "${GREEN}✓${NC} $file exists"
    else
        echo -e "${RED}✗${NC} $file NOT found"
        ((ERRORS++))
    fi
done

# Check folders
TACOS_DIRS=(
    "library"
    "models"
    "notes"
    "maps"
)

for dir in "${TACOS_DIRS[@]}"; do
    if [ -d "$SCRIPT_DIR/$dir" ]; then
        FILES=$(find "$SCRIPT_DIR/$dir" -type f | wc -l)
        echo -e "${GREEN}✓${NC} $dir/ exists ($FILES files)"
    else
        echo -e "${RED}✗${NC} $dir/ NOT found"
        ((ERRORS++))
    fi
done

echo ""
echo "Checking model files..."

# Check for GGUF models
if ls "$SCRIPT_DIR/models"/*.gguf 1> /dev/null 2>&1; then
    MODEL_COUNT=$(ls -1 "$SCRIPT_DIR/models"/*.gguf 2>/dev/null | wc -l)
    echo -e "${GREEN}✓${NC} Found $MODEL_COUNT GGUF model(s)"
else
    echo -e "${YELLOW}⚠${NC} No GGUF models found in models/"
    ((WARNINGS++))
fi

echo ""
echo "System Information..."
echo "  OS: $(uname -s)"
echo "  Kernel: $(uname -r)"
if [ -f /proc/device-tree/model ]; then
    echo "  Device: $(cat /proc/device-tree/model 2>/dev/null || echo 'Unknown')"
fi
echo "  CPU Cores: $(nproc || echo 'Unknown')"
echo "  Memory: $(free -h | grep Mem | awk '{print $2}' || echo 'Unknown')"
echo ""

echo "=========================================="
if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}✓ TACOS is ready to use!${NC}"
    echo ""
    echo "Start TACOS:"
    echo "  cd $SCRIPT_DIR"
    echo "  source venv/bin/activate"
    echo "  python3 TACOSv2v5.py"
    EXIT_CODE=0
elif [ $ERRORS -eq 0 ]; then
    echo -e "${YELLOW}⚠ TACOS can run but some features are missing${NC}"
    echo "Optional packages not installed. Check setup output."
    EXIT_CODE=0
else
    echo -e "${RED}✗ TACOS installation FAILED${NC}"
    echo "Fix $ERRORS error(s) before proceeding"
    echo ""
    echo "Try running setup again:"
    echo "  sudo bash setup_rpi.sh"
    EXIT_CODE=1
fi
echo "=========================================="
echo ""

exit $EXIT_CODE
