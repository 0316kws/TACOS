# Sync TACOS folder to Raspberry Pi via SSH
# Usage: .\sync_to_pi.ps1 -PiIP 192.168.1.100 -Username pi -Password your_password

param(
    [Parameter(Mandatory=$true)]
    [string]$PiIP,
    
    [Parameter(Mandatory=$false)]
    [string]$Username = "pi",
    
    [Parameter(Mandatory=$false)]
    [string]$Password = ""
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SourcePath = "$ScriptDir\*"
$DestPath = "/home/$Username/TACOS"

Write-Host "Syncing TACOS folder to Pi at $PiIP..."
Write-Host "Source: $ScriptDir"
Write-Host "Destination: $DestPath"
Write-Host ""

# Using SCP to copy files
# Note: You may need to install Putty/pscp.exe or use Windows 10+ built-in ssh
# For now, we'll create a bash script for the Pi side

$ssh_command = @"
mkdir -p $DestPath
"@

Write-Host "Creating destination directory on Pi..."
# This requires SSH access - will work once your Pi boots

Write-Host ""
Write-Host "Once your Pi is ready, run this command in PowerShell:"
Write-Host "scp -r '$ScriptDir\*' $($Username)@$($PiIP):$DestPath"
Write-Host ""
Write-Host "Or use:"
Write-Host "pscp.exe -r '$ScriptDir\*' $($Username)@$($PiIP):$DestPath"
