# GitHub Contribution Graph Monitor - Setup Guide

## Overview
This script continuously monitors a GitHub user's contribution graph and generates PNG images that update automatically whenever contributions change.

## Prerequisites

### 1. Install Python Dependencies
```bash
python -m venv venv
pip install requests pillow
```

### 2. Create a GitHub Personal Access Token (Recommended)
Having a token increases your API rate limit from 60 to 5000 requests per hour.

1. Go to: https://github.com/settings/tokens
2. Click "Generate new token" → "Generate new token (classic)"
3. Select scopes: `read:user`
4. Copy the token (you'll only see it once)

---

## Setup (5 Minutes)

### Step 1: Choose a Folder Location
Pick where you want to keep this code. For example:
```bash
mkdir -p ~/projects/github-contribution-monitor
cd ~/projects/github-contribution-monitor
```

Or if you prefer:
```bash
mkdir -p ~/.config/github-contribution-monitor
cd ~/.config/github-contribution-monitor
```

### Step 2: Place the Files
Copy these files into your chosen folder:
- `github_contribution_monitor.py`
- `setup.sh`
- `.env` (create this - see below)

### Step 3: Create a `.env` File
In your folder, create a file called `.env` with your configuration:

```bash
# .env file
GITHUB_USERNAME=YOUR_USERNAME
GITHUB_TOKEN=ghp_YOUR_TOKEN_HERE
OUTPUT_PATH=./contribution_graph.png
CHECK_INTERVAL=900
```

### Step 4: Run the Setup Script
```bash
chmod +x setup.sh
./setup.sh
```

This will:
1. Verify Python 3 is installed
2. Install dependencies
3. Create the user-level systemd service
4. Generate the initial image

### Step 5: Verify It Works
```bash
# Check service status
systemctl --user status github-contribution-monitor

# View logs
journalctl --user -u github-contribution-monitor -f

# Or check if the image was created
ls -lh contribution_graph.png
```

---

## Managing the Service

The service runs as your user, **not as root** (safer!).

### Start/Stop/Restart
```bash
# Start the service
systemctl --user start github-contribution-monitor

# Stop the service
systemctl --user stop github-contribution-monitor

# Restart
systemctl --user restart github-contribution-monitor

# Check status
systemctl --user status github-contribution-monitor
```

### View Logs
```bash
# Real-time logs
journalctl --user -u github-contribution-monitor -f

# Last 50 lines
journalctl --user -u github-contribution-monitor -n 50

# Today's logs only
journalctl --user -u github-contribution-monitor --since today
```

### Enable Auto-Start on Boot
```bash
systemctl --user enable github-contribution-monitor
```

### Disable Auto-Start on Boot
```bash
systemctl --user disable github-contribution-monitor
```

### Check If Auto-Start is Enabled
```bash
systemctl --user is-enabled github-contribution-monitor
```

---

## Configuration

### Changing Settings Later
Edit your `.env` file:
```bash
nano .env
```

Then restart the service:
```bash
systemctl --user restart github-contribution-monitor
```


### Generated Image
The PNG file contains:
- **Title:** Username and "GitHub Contributions"
- **Contribution grid:** 52 weeks × 7 days (like your GitHub profile)
- **Color scale:** Light gray (no contributions) to dark green (25+ contributions)
- **Statistics:** Total contributions in the last year
- **Timestamp:** When the image was last updated

---

## Uninstall

To completely remove:
```bash
# Stop and disable the service
systemctl --user stop github-contribution-monitor
systemctl --user disable github-contribution-monitor

# Remove the systemd service file
rm ~/.config/systemd/user/github-contribution-monitor.service

# Reload systemd
systemctl --user daemon-reload

# Delete your project folder
rm -rf ~/projects/github-contribution-monitor
```

