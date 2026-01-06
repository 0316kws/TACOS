#!/bin/bash

# TACOS Setup Script for Raspberry Pi OS Lite 64-bit
# Run this script on the Raspberry Pi before running TACOS
# Usage: sudo bash setup_rpi.sh

set -e

echo "=========================================="
echo "TACOS Raspberry Pi OS Lite Setup"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
   echo "ERROR: This script must be run with sudo"
   exit 1
fi

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "[1/5] Updating system packages..."
apt-get update
apt-get upgrade -y

echo "[2/5] Installing system dependencies..."
# Build essentials for compiling Python packages
apt-get install -y \
    build-essential \
    python3-dev \
    python3-pip \
    python3-venv

# Dependencies for PDF handling and system monitoring
apt-get install -y \
    libpoppler-cpp-dev \
    pkg-config

# GPS support (optional but recommended)
apt-get install -y \
    gpsd \
    gpsd-clients

# Serial port support
apt-get install -y \
    libportaudio2 \
    libportaudiocpp0

echo "[3/5] Installing MuPDF (for PDF viewing)..."
apt-get install -y \
    mupdf \
    mupdf-tools

echo "[4/5] Installing GPXSee (for map/GPS visualization)..."
apt-get install -y \
    gpxsee

echo "[5/5] Installing Python dependencies..."
# Create virtual environment (optional but recommended)
if [ ! -d "$SCRIPT_DIR/venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv "$SCRIPT_DIR/venv"
fi

# Activate virtual environment and install requirements
source "$SCRIPT_DIR/venv/bin/activate"

# Upgrade pip
pip install --upgrade pip setuptools wheel

# Install llama-cpp-python with specific flags for ARM64
echo "Installing llama-cpp-python (this may take several minutes)..."
export CMAKE_ARGS="-DLLAMA_ARM64=on"
pip install --no-cache-dir llama-cpp-python==0.2.70

# Install remaining requirements
pip install --no-cache-dir -r "$SCRIPT_DIR/requirements.txt"

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "To run TACOS:"
echo "  1. cd $SCRIPT_DIR"
echo "  2. source venv/bin/activate"
echo "  3. python3 TACOSv2v5.py"
echo ""
echo "Optional: Enable GPSd service"
echo "  sudo systemctl enable gpsd"
echo "  sudo systemctl start gpsd"
echo ""
