#!/usr/bin/env python3
"""
GitHub Contribution Graph Monitor
Continuously monitors a GitHub user's contribution graph and generates PNG images.
Updates every 15 minutes (or on a custom schedule).
"""

import os
import sys
import time
import json
import hashlib
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageFont
import logging

# Load .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('contribution_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class GitHubContributionMonitor:
    """Monitor GitHub user contributions and generate visual graphs."""
    
    # GitHub GraphQL API endpoint
    GITHUB_API_URL = "https://api.github.com/graphql"
    
    GRID_SIZE = 12  # pixels per day square
    SPACING = 2     # pixels between squares
    
    def __init__(self, username: str, token: Optional[str] = None, output_path: str = "contribution_graph.png", dark_mode: bool = False):
        """
        Initialize the monitor.
        
        Args:
            username: GitHub username to monitor
            token: GitHub personal access token (optional but recommended for higher rate limits)
            output_path: Path where the image will be saved
            dark_mode: Enable dark mode theme (default: False)
        """
        self.username = username
        self.token = token
        self.output_path = output_path
        self.last_hash = None
        self.dark_mode = dark_mode
        
        # Set colors based on dark mode
        if self.dark_mode:
            self.COLORS = {
                0: (21, 27, 35),
                1: (3, 58, 22),
                2: (25, 108, 46),
                3: (46, 160, 67),
                4: (86, 211, 101),
            }
            self.BG_COLOR = (13, 17, 23)
            self.TEXT_COLOR = (230, 237, 243)
            self.BORDER_COLOR = (48, 54, 61)
            self.LABEL_COLOR = (139, 148, 155)
        else:
            self.COLORS = {
                0: (235, 237, 239),
                1: (196, 232, 201),
                2: (145, 215, 167),
                3: (79, 195, 130),
                4: (16, 161, 79),
            }
            self.BG_COLOR = (255, 255, 255)
            self.TEXT_COLOR = (0, 0, 0)
            self.BORDER_COLOR = (200, 200, 200)
            self.LABEL_COLOR = (150, 150, 150)
        
        # Create output directory if it doesn't exist
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized monitor for user: {username} (dark_mode={dark_mode})")
    
    def fetch_contribution_data(self) -> Optional[dict]:
        """
        Fetch contribution data from GitHub using GraphQL.
        
        Returns:
            Dictionary with week data or None if fetch fails
        """
        from_date = (datetime.utcnow() - timedelta(days=182)).strftime("%Y-%m-%dT00:00:00Z")
        to_date   = datetime.utcnow().strftime("%Y-%m-%dT23:59:59Z")

        query = """
        query {
            user(login: "%s") {
                contributionsCollection(from: "%s", to: "%s") {
                    contributionCalendar {
                        totalContributions
                        weeks {
                            contributionDays {
                                date
                                contributionCount
                                weekday
                            }
                        }
                    }
                }
            }
        }
        """ % (self.username, from_date, to_date)
        
        headers = {
            "Content-Type": "application/json",
        }
        
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        
        try:
            response = requests.post(
                self.GITHUB_API_URL,
                json={"query": query},
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Check for GraphQL errors
            if "errors" in data:
                logger.error(f"GraphQL error: {data['errors']}")
                return None
            
            return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch data: {e}")
            return None
    
    def get_contribution_level(self, count: int) -> int:
        """
        Convert contribution count to level (0-4) for coloring.
        
        Args:
            count: Number of contributions
            
        Returns:
            Level from 0 to 4
        """
        if count == 0:
            return 0
        elif count <= 4:
            return 1
        elif count <= 9:
            return 2
        elif count <= 24:
            return 3
        else:
            return 4
    
    def generate_image(self, calendar_data: dict) -> bool:
        """
        Generate and save the contribution graph image.
        
        Args:
            calendar_data: Contribution calendar data from GitHub
            
        Returns:
            True if successful, False otherwise
        """
        try:
            weeks = calendar_data["weeks"]

            SQUARE = 11   # px per day square
            GAP    = 3    # px between squares
            STEP   = SQUARE + GAP

            LEFT_PAD   = 32   # room for Mon/Wed/Fri labels
            TOP_PAD    = 22   # room for month labels
            RIGHT_PAD  = 12
            BOTTOM_PAD = 28   # room for legend row

            num_weeks  = len(weeks)
            img_width  = LEFT_PAD + num_weeks * STEP + RIGHT_PAD
            img_height = TOP_PAD  + 7 * STEP          + BOTTOM_PAD

            img  = Image.new("RGB", (img_width, img_height), color=self.BG_COLOR)
            draw = ImageDraw.Draw(img)

            # Font — fall back gracefully
            try:
                font = ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 9)
            except Exception:
                font = ImageFont.load_default()

            # ── Month labels (top) ──────────────────────────────────────────
            MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            last_month = None
            for week_idx, week in enumerate(weeks):
                if not week["contributionDays"]:
                    continue
                date  = datetime.strptime(
                    week["contributionDays"][0]["date"], "%Y-%m-%d")
                month = date.month
                if month != last_month:
                    x = LEFT_PAD + week_idx * STEP
                    draw.text(
                        (x, 4),
                        MONTH_NAMES[month - 1],
                        fill=self.LABEL_COLOR,
                        font=font
                    )
                    last_month = month

            # ── Day labels — only Mon (1), Wed (3), Fri (5) ────────────────
            DAY_LABELS = {1: "Mon", 3: "Wed", 5: "Fri"}
            for day_idx, label in DAY_LABELS.items():
                y = TOP_PAD + day_idx * STEP + (SQUARE // 2) - 4
                draw.text((0, y), label, fill=self.LABEL_COLOR, font=font)

            # ── Contribution grid ───────────────────────────────────────────
            for week_idx, week in enumerate(weeks):
                x = LEFT_PAD + week_idx * STEP
                for day_idx, day in enumerate(week["contributionDays"]):
                    y     = TOP_PAD + day_idx * STEP
                    level = self.get_contribution_level(day["contributionCount"])
                    draw.rectangle(
                        [x, y, x + SQUARE - 1, y + SQUARE - 1],
                        fill=self.COLORS[level]
                    )

            # ── Bottom row: learn-link left, legend right ───────────────────
            bottom_y = img_height - BOTTOM_PAD + 10

            draw.text(
                (LEFT_PAD, bottom_y),
                "Learn how we count contributions",
                fill=self.LABEL_COLOR,
                font=font
            )

            # Legend squares (10 px, no border, same style as grid)
            LSQ  = 10
            LGAP = 3

            # measure "Less" and "More" to right-align the block
            less_w = draw.textbbox((0, 0), "Less", font=font)[2]
            more_w = draw.textbbox((0, 0), "More", font=font)[2]
            block_w = (less_w + LGAP + 5 * (LSQ + LGAP) + more_w)
            lx = img_width - RIGHT_PAD - block_w

            draw.text((lx, bottom_y), "Less", fill=self.LABEL_COLOR, font=font)
            lx += less_w + LGAP

            for level in range(5):
                draw.rectangle(
                    [lx, bottom_y, lx + LSQ - 1, bottom_y + LSQ - 1],
                    fill=self.COLORS[level]
                )
                lx += LSQ + LGAP

            draw.text((lx, bottom_y), "More", fill=self.LABEL_COLOR, font=font)

            img.save(self.output_path)
            logger.info(f"Image saved to {self.output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to generate image: {e}")
            return False
    
    def has_data_changed(self, calendar_data: dict) -> bool:
        """
        Check if the contribution data has changed since last check.
        
        Args:
            calendar_data: New contribution calendar data
            
        Returns:
            True if data has changed, False otherwise
        """
        # Create a hash of the data to detect changes
        data_string = json.dumps(calendar_data, sort_keys=True)
        current_hash = hashlib.md5(data_string.encode()).hexdigest()
        
        if current_hash != self.last_hash:
            self.last_hash = current_hash
            return True
        
        return False
    
    def run(self, check_interval: int = 900):
        """
        Run the monitor in a continuous loop.
        
        Args:
            check_interval: Seconds between checks (default: 900 = 15 minutes)
        """
        logger.info(f"Starting monitor with {check_interval}s check interval")
        
        try:
            while True:
                logger.info("Checking for contribution updates...")
                
                calendar_data = self.fetch_contribution_data()
                
                if calendar_data is None:
                    logger.warning("Failed to fetch data, retrying in next cycle")
                    time.sleep(check_interval)
                    continue
                
                if self.has_data_changed(calendar_data):
                    logger.info("Data changed, generating new image...")
                    if self.generate_image(calendar_data):
                        logger.info("✓ Image updated successfully")
                    else:
                        logger.error("✗ Failed to generate image")
                else:
                    logger.info("No changes detected")
                
                logger.info(f"Next check in {check_interval} seconds")
                time.sleep(check_interval)
        
        except KeyboardInterrupt:
            logger.info("Monitor stopped by user")
            sys.exit(0)
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            sys.exit(1)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Monitor GitHub user contributions and generate graph images"
    )
    parser.add_argument(
        "username",
        help="GitHub username to monitor"
    )
    parser.add_argument(
        "-o", "--output",
        default="contribution_graph.png",
        help="Output image path (default: contribution_graph.png)"
    )
    parser.add_argument(
        "-t", "--token",
        help="GitHub personal access token (optional, improves rate limits)"
    )
    parser.add_argument(
        "-i", "--interval",
        type=int,
        default=900,
        help="Check interval in seconds (default: 900 = 15 minutes)"
    )
    parser.add_argument(
        "-d", "--dark-mode",
        action="store_true",
        help="Enable dark mode"
    )
    
    args = parser.parse_args()
    
    monitor = GitHubContributionMonitor(
        username=args.username,
        token=args.token,
        output_path=args.output,
        dark_mode=args.dark_mode or os.getenv('DARK_MODE', '').lower() == 'true'
    )
    
    # Generate initial image
    logger.info("Generating initial image...")
    calendar_data = monitor.fetch_contribution_data()
    if calendar_data:
        monitor.generate_image(calendar_data)
        monitor.last_hash = hashlib.md5(
            json.dumps(calendar_data, sort_keys=True).encode()
        ).hexdigest()
    
    # Start monitoring
    monitor.run(check_interval=args.interval)


if __name__ == "__main__":
    main()
