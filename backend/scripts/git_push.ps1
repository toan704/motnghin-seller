param([string]$Message = "update")
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path "$PSScriptRoot\..\..")
if (-not (Test-Path ".git")) { git init }
git branch -M main
if (-not (git remote)) { git remote add origin https://github.com/toan704/motnghin-seller.git }
git add -A
git commit -m $Message
git push -u origin main
