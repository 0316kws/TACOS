# SYNCING TACOS TO RASPBERRY PI

## Simplest Method: SSH/SCP

Once your Raspberry Pi boots with the new OS:

### Step 1: Find your Pi's IP address
On the Pi, open terminal and run:
```bash
hostname -I
```
Note down the IP (e.g., 192.168.1.100)

### Step 2: From your Windows PC, open PowerShell and run:
```powershell
scp -r "C:\Users\jacek\Documents\TACOS\*" pi@192.168.1.100:/home/pi/TACOS
```
Replace `192.168.1.100` with your Pi's actual IP.

It will prompt for password (default is `raspberry` on fresh Pi OS).

### Step 3: For future updates, just run the same command again
It will update only changed files.

## Alternative: Enable SSH key authentication (optional)
This avoids typing password every time:
1. On Pi: `ssh-keygen -t rsa` (accept defaults)
2. Copy pubkey to Windows, use it with scp

## Notes:
- First sync of all files may take several minutes (models folder is large)
- Large files (models/*.gguf) may timeout - you can sync just the code first, then models separately
- Make sure Pi and Windows PC are on the same network
