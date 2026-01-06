#!/usr/bin/env python3
"""
TACOS USB Stick Preparation Helper
Use this to prepare a USB stick with TACOS for deployment to Raspberry Pi 5
"""

import os
import shutil
import sys
from pathlib import Path

def main():
    print("=" * 60)
    print("TACOS USB Stick Preparation Helper")
    print("=" * 60)
    print()
    
    # Find TACOS directory
    tacos_dir = Path(__file__).parent
    print(f"TACOS directory: {tacos_dir}")
    print()
    
    # Ask for USB stick mount point
    if sys.platform == "win32":
        print("Windows detected.")
        while True:
            usb_drive = input("Enter USB drive letter (e.g., E:): ").strip()
            if not usb_drive.endswith(":"):
                usb_drive += ":"
            usb_path = Path(usb_drive)
            
            # Check if drive exists and is accessible
            try:
                # Try to list the drive to verify it's accessible
                list(usb_path.iterdir())
                break
            except (OSError, PermissionError) as e:
                print(f"ERROR: Cannot access {usb_drive}")
                print(f"  Reason: {e}")
                print(f"  Make sure:")
                print(f"    1. USB stick is inserted")
                print(f"    2. USB stick is formatted (FAT32, exFAT, or NTFS)")
                print(f"    3. You have permission to access the drive")
                print(f"    4. Drive letter is correct\n")
                retry = input("Try again? (y/n): ").strip().lower()
                if retry != 'y':
                    print("Cancelled.")
                    sys.exit(1)
    elif sys.platform == "darwin":
        print("macOS detected.")
        print("Mount your USB stick and provide the mount path.")
        while True:
            usb_input = input("USB mount point (e.g., /Volumes/TACOS): ").strip()
            usb_path = Path(usb_input)
            if usb_path.exists():
                break
            print(f"ERROR: {usb_path} does not exist")
            retry = input("Try again? (y/n): ").strip().lower()
            if retry != 'y':
                print("Cancelled.")
                sys.exit(1)
    else:  # Linux
        print("Linux detected.")
        while True:
            usb_input = input("USB mount point (e.g., /mnt/usb): ").strip()
            usb_path = Path(usb_input)
            if usb_path.exists():
                break
            print(f"ERROR: {usb_path} does not exist")
            print("Mount your USB stick first:")
            print("  sudo mkdir -p /mnt/usb")
            print("  sudo mount /dev/sda1 /mnt/usb  # adjust device as needed")
            retry = input("Try again? (y/n): ").strip().lower()
            if retry != 'y':
                print("Cancelled.")
                sys.exit(1)
    
    print()
    print("Files to copy:")
    print("-" * 60)
    
    items_to_copy = [
        "TACOSv2v5.py",
        "requirements.txt",
        "setup_rpi.sh",
        "README.md",
        "QUICK_START.txt",
        "library",
        "models",
        "notes",
        "maps",
    ]
    
    total_size = 0
    for item in items_to_copy:
        item_path = tacos_dir / item
        if item_path.exists():
            if item_path.is_dir():
                size = 0
                skipped = 0
                try:
                    for f in item_path.rglob("*"):
                        try:
                            size += f.stat().st_size
                        except (FileNotFoundError, OSError):
                            skipped += 1
                except Exception:
                    pass
                print(f"  ✓ {item}/ ({size / (1024**3):.2f} GB)" + (f" [{skipped} files skipped due to long path]" if skipped > 0 else ""))
            else:
                size = item_path.stat().st_size
                print(f"  ✓ {item} ({size / 1024:.1f} KB)")
            total_size += size
        else:
            print(f"  ✗ {item} (MISSING)")
    
    print("-" * 60)
    print(f"Total size: {total_size / (1024**3):.2f} GB")
    print()
    
    # Check USB space
    try:
        stats = os.statvfs(str(usb_path)) if sys.platform != "win32" else None
        if stats:
            free_space = stats.f_bavail * stats.f_frsize
            print(f"Available on USB: {free_space / (1024**3):.2f} GB")
            if total_size > free_space:
                print("WARNING: Not enough space on USB stick!")
                sys.exit(1)
    except Exception as e:
        print(f"Could not check USB space: {e}")
    
    # Confirm copy
    print()
    confirm = input("Copy TACOS to USB stick? (y/N): ").strip().lower()
    if confirm != "y":
        print("Cancelled.")
        sys.exit(0)
    
    print()
    print("Copying...")
    
    # Create TACOS folder on USB
    usb_tacos = usb_path / "TACOS"
    if usb_tacos.exists():
        remove = input(f"{usb_tacos} already exists. Remove it? (y/N): ").strip().lower()
        if remove == "y":
            shutil.rmtree(usb_tacos)
        else:
            print("Cancelled.")
            sys.exit(1)
    
    usb_tacos.mkdir(parents=True, exist_ok=True)
    
    # Copy each item
    for item in items_to_copy:
        src = tacos_dir / item
        dst = usb_tacos / item
        
        if not src.exists():
            print(f"  ⚠ Skipping {item} (not found)")
            continue
        
        try:
            if src.is_dir():
                if dst.exists():
                    shutil.rmtree(dst)
                # Copy directory tree, skipping files with long paths
                dst.mkdir(parents=True, exist_ok=True)
                for root, dirs, files in os.walk(src):
                    for dir_name in dirs:
                        try:
                            src_subdir = Path(root) / dir_name
                            dst_subdir = Path(str(dst) + str(src_subdir).replace(str(src), ""))
                            dst_subdir.mkdir(parents=True, exist_ok=True)
                        except OSError:
                            pass
                    for file_name in files:
                        try:
                            src_file = Path(root) / file_name
                            dst_file = Path(str(dst) + str(src_file).replace(str(src), ""))
                            dst_file.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src_file, dst_file)
                        except (FileNotFoundError, OSError, shutil.Error) as e:
                            # Skip files with paths too long or other access issues
                            pass
                print(f"  ✓ Copied {item}/")
            else:
                shutil.copy2(src, dst)
                print(f"  ✓ Copied {item}")
        except Exception as e:
            print(f"  ✗ Error copying {item}: {e}")
    
    print()
    print("=" * 60)
    print("✓ TACOS ready on USB stick!")
    print("=" * 60)
    print()
    print("Next steps on Raspberry Pi:")
    print("  1. Mount USB: sudo mkdir -p /mnt/usb && sudo mount /dev/sda1 /mnt/usb")
    print("  2. Copy: cp -r /mnt/usb/TACOS ~/TACOS && cd ~/TACOS")
    print("  3. Setup: sudo bash setup_rpi.sh")
    print("  4. Run: source venv/bin/activate && python3 TACOSv2v5.py")
    print()

if __name__ == "__main__":
    main()
