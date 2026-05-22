#!/bin/bash

# GitHub Contribution Monitor - Setup Script
# Creates a user-level systemd service for continuous monitoring

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON3=$(which python3)
SYSTEMD_DIR="$HOME/.config/systemd/user"
SERVICE_FILE="$SYSTEMD_DIR/github-contribution-monitor.service"

echo "================================================"
echo "GitHub Contribution Monitor - Setup"
echo "================================================"
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install it first."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if .env file exists
if [ ! -f "$SCRIPT_DIR/.env" ]; then
    echo ""
    echo "❌ .env file not found!"
    echo ""
    echo "Please create a .env file in $SCRIPT_DIR with the following:"
    echo ""
    echo "  GITHUB_USERNAME=your_username"
    echo "  GITHUB_TOKEN=your_token_here"
    echo "  OUTPUT_PATH=./contribution_graph.png"
    echo "  CHECK_INTERVAL=900"
    echo ""
    echo "You can create it with:"
    echo "  cat > $SCRIPT_DIR/.env << EOF"
    echo "GITHUB_USERNAME=your_username"
    echo "GITHUB_TOKEN=your_token_here"
    echo "OUTPUT_PATH=./contribution_graph.png"
    echo "CHECK_INTERVAL=900"
    echo "EOF"
    echo ""
    exit 1
fi

echo "✓ .env file found"
echo ""

# Load configuration from .env
export $(grep -v '^#' "$SCRIPT_DIR/.env" | xargs)

# Validate required variables
if [ -z "$GITHUB_USERNAME" ]; then
    echo "❌ GITHUB_USERNAME not set in .env"
    exit 1
fi

echo "Configuration loaded from .env:"
echo "  Username: $GITHUB_USERNAME"
echo "  Token: $([ -z "$GITHUB_TOKEN" ] && echo "Not set" || echo "Set")"
echo "  Output: $OUTPUT_PATH"
echo "  Interval: ${CHECK_INTERVAL:-900}s"
echo ""

# Install dependencies
echo "Installing Python dependencies..."
python3 -m pip install --quiet requests pillow 2>/dev/null || {
    echo "⚠️  pip install had warnings, but continuing..."
}
echo "✓ Dependencies installed"
echo ""

# Create systemd user directory if it doesn't exist
mkdir -p "$SYSTEMD_DIR"

# Create systemd service file
echo "Creating systemd user service..."

cat > "$SERVICE_FILE" << EOF
[Unit]
Description=GitHub Contribution Graph Monitor
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=$SCRIPT_DIR
Environment="PATH=$PATH"
ExecStart=$PYTHON3 $SCRIPT_DIR/github_contribution_monitor.py \\
  -o "$SCRIPT_DIR/$OUTPUT_PATH" \\
  -i ${CHECK_INTERVAL:-900} \\
  $([ -n "$GITHUB_TOKEN" ] && echo "-t \"$GITHUB_TOKEN\"") \\
  $GITHUB_USERNAME
Restart=on-failure
RestartSec=60
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
EOF

echo "✓ Service file created at: $SERVICE_FILE"
echo ""

# Reload systemd user daemon
echo "Reloading systemd user daemon..."
systemctl --user daemon-reload
echo "✓ Systemd reloaded"
echo ""

# Enable the service
echo "Enabling service (auto-start on boot)..."
systemctl --user enable github-contribution-monitor.service
echo "✓ Service enabled"
echo ""

# Start the service
echo "Starting service..."
systemctl --user start github-contribution-monitor.service
echo "✓ Service started"
echo ""

# Show status
echo "================================================"
echo "✓ Setup Complete!"
echo "================================================"
echo ""
echo "Service Status:"
systemctl --user status github-contribution-monitor.service --no-pager | head -10
echo ""
echo "Useful Commands:"
echo ""
echo "  View logs (real-time):"
echo "    journalctl --user -u github-contribution-monitor -f"
echo ""
echo "  View logs (last 50 lines):"
echo "    journalctl --user -u github-contribution-monitor -n 50"
echo ""
echo "  Check service status:"
echo "    systemctl --user status github-contribution-monitor"
echo ""
echo "  Stop service:"
echo "    systemctl --user stop github-contribution-monitor"
echo ""
echo "  Restart service:"
echo "    systemctl --user restart github-contribution-monitor"
echo ""
echo "  Disable auto-start:"
echo "    systemctl --user disable github-contribution-monitor"
echo ""
echo "Configuration file: $SCRIPT_DIR/.env"
echo "Service file: $SERVICE_FILE"
echo ""
echo "The service is now running and will:"
echo "  • Check for contribution changes every ${CHECK_INTERVAL:-900} seconds"
echo "  • Auto-restart if it crashes"
echo "  • Auto-start on boot"
echo "  • Keep all logs in journalctl"
echo ""
