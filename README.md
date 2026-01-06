# TACOS - Tactical Assistance & Combat Operations System
## Raspberry Pi 5 Deployment Guide

### Prerequisites
- Raspberry Pi 5 (4GB+ RAM recommended, 8GB+ preferred for LLM)
- Raspberry Pi OS Lite 64-bit installed
- USB stick for file transfer
- Network access initially (for setup only)

### Deployment Steps

#### 1. Copy TACOS to USB Stick (on your main computer)
All files in this directory should be copied to a USB stick:
```
TACOS/
├── TACOSv2v5.py          (main application)
├── requirements.txt       (Python dependencies)
├── setup_rpi.sh          (installation script for Pi)
├── library/              (offline knowledge base)
├── models/               (GGUF model files)
├── notes/                (user notes storage)
└── maps/                 (offline map data)
```

#### 2. Transfer to Raspberry Pi
1. Plug USB stick into Raspberry Pi
2. Mount the USB stick:
   ```bash
   sudo mkdir -p /mnt/usb
   sudo mount /dev/sda1 /mnt/usb  # Adjust /dev/sda1 if needed
   ```
3. Copy to home directory:
   ```bash
   cp -r /mnt/usb/TACOS ~/TACOS
   cd ~/TACOS
   ```

#### 3. Run Setup Script (ONLY ONCE)
```bash
sudo bash setup_rpi.sh
```

This will:
- Update system packages
- Install build tools and libraries
- Install mupdf (PDF viewer)
- Install gpxsee (map application)
- Install gpsd (GPS daemon)
- Create Python virtual environment
- Install all Python dependencies with ARM64 optimization

**⚠️ This takes 20-40 minutes. Be patient.**

#### 4. Run TACOS
```bash
cd ~/TACOS
source venv/bin/activate
python3 TACOSv2v5.py
```

### System Requirements

**Disk Space:**
- Base installation: ~500MB
- Models (GGUF files): varies (see models/ folder)
- Library/maps: varies (see library/ and maps/ folders)

**RAM:**
- Minimum: 2GB (Lite OS + TACOS only)
- Recommended: 4GB+ (for comfortable LLM operation)
- Preferred: 8GB (for faster inference)

**Power:**
- Typical idle: 2-3W
- During LLM inference: 8-10W
- During GPS: +1-2W

### Optional: Enable GPSd as Service
If you have GPS hardware connected:
```bash
sudo systemctl enable gpsd
sudo systemctl start gpsd
```

### Troubleshooting

**ImportError: llama_cpp**
- Run setup script again: `sudo bash setup_rpi.sh`

**Model not found**
- Ensure GGUF files are in `models/` directory
- Check disk space with `df -h`

**GPS not working**
- Verify device: `ls /dev/tty*`
- Test with: `gpsd -D 5 /dev/ttyACM0`

**Low performance**
- Reduce context size in code if needed
- Run with fewer threads: edit `n_threads` in load_llm()
- Close other applications

### System Specs Detected
TACOS auto-detects:
- CPU cores (thread allocation)
- RAM available
- CPU temperature (Linux only)
- Battery status (if available)
- Disk usage

### File Structure
```
TACOS/
├── TACOSv2v5.py          - Main executable
├── requirements.txt      - Python package list
├── setup_rpi.sh         - Setup automation
├── library/             - Offline library (PDFs, guides)
│   ├── bible_versions/
│   ├── combat_guides/
│   ├── farming_guides/
│   ├── fishing_guides/
│   ├── fitness_guides/
│   ├── food_preservation/
│   ├── hunting_guides/
│   ├── knot_guides/
│   ├── material_guides/
│   ├── medicine_guides/
│   ├── military_manuals/
│   ├── offgrid_homesteading/
│   ├── psychological_guides/
│   ├── shelter_guides/
│   ├── survival_guides/
│   └── weapons_guides/
├── models/              - GGUF model files
│   └── nous-hermes-2-mistral-7b.Q4_K_M.gguf
├── notes/               - User-created notes
├── maps/                - Offline map data
│   └── osm-2020-02-10-v3.11_europe_germany.mbtiles
├── tacos.db             - Search index (auto-created)
└── venv/                - Python environment (auto-created)
```

### Database & Search
- On first run, the Global Search function will create an SQLite FTS5 index
- This scans all PDFs in the library/
- Indexing takes a few minutes but only happens once
- Subsequent searches are instant

### Performance Tips
1. **Keep it simple:** Close unnecessary terminal windows
2. **Power discipline:** Use System Stats to monitor CPU/temp
3. **LLM efficiency:** Use shorter context for faster responses
4. **GPS:** Enable GPSd service to reduce initialization time
5. **Battery:** Monitor battery status in System Stats

### Network Operation
TACOS requires **NO internet connection** after initial setup. It's fully offline:
- ✅ All guides in library/
- ✅ Models pre-downloaded
- ✅ Maps offline (mbtiles format)
- ✅ GPSd daemon is independent
- ✅ Fully functional isolated from network

### Contact / Support
Review the embedded system prompt in TACOSv2v5.py for design philosophy.
All components are designed for austere, denied, low-power environments.

---
**Last Updated:** 2026-01-04
**Version:** TACOS v2.5
**Target:** Raspberry Pi 5, Raspberry Pi OS Lite 64-bit
