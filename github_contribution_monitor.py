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
from dotenv import load_dotenv
# Load .env file if it exists

try:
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
                0: (30, 30, 30),
                1: (0, 109, 50),
                2: (26, 152, 76),
                3: (39, 195, 95),
                4: (56, 211, 112),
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
        query = """
        query {
            user(login: "%s") {
                contributionsCollection {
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
        """ % self.username
        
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
            
            # Calculate image dimensions
            num_weeks = len(weeks)
            img_width = (num_weeks * (self.GRID_SIZE + self.SPACING)) + self.SPACING + 100
            img_height = (7 * (self.GRID_SIZE + self.SPACING)) + self.SPACING + 150
            
            # Create image with appropriate background
            img = Image.new("RGB", (img_width, img_height), color=self.BG_COLOR)
            draw = ImageDraw.Draw(img)
            
            # Try to load a nice font, fall back to default
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
                label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
                info_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
            except:
                title_font = ImageFont.load_default()
                label_font = ImageFont.load_default()
                info_font = ImageFont.load_default()
            
            # Draw title
            title = f"{self.username}'s GitHub Contributions"
            bbox = draw.textbbox((0, 0), title, font=title_font)
            title_width = bbox[2] - bbox[0]
            draw.text(
                ((img_width - title_width) // 2, 20),
                title,
                fill=self.TEXT_COLOR,
                font=title_font
            )
            
            # Draw info line
            total_contributions = calendar_data["totalContributions"]
            info_text = f"Total Contributions (Last Year): {total_contributions}"
            bbox = draw.textbbox((0, 0), info_text, font=info_font)
            info_width = bbox[2] - bbox[0]
            draw.text(
                ((img_width - info_width) // 2, 55),
                info_text,
                fill=self.LABEL_COLOR,
                font=info_font
            )
            
            # Draw weekday labels
            weekdays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
            for day_idx, day_name in enumerate(weekdays):
                y = 100 + day_idx * (self.GRID_SIZE + self.SPACING)
                draw.text((10, y), day_name, fill=self.LABEL_COLOR, font=label_font)
            
            # Draw contribution grid
            x_offset = 50
            y_offset = 100
            
            for week_idx, week in enumerate(weeks):
                x = x_offset + week_idx * (self.GRID_SIZE + self.SPACING)
                
                for day_idx, day in enumerate(week["contributionDays"]):
                    y = y_offset + day_idx * (self.GRID_SIZE + self.SPACING)
                    
                    count = day["contributionCount"]
                    level = self.get_contribution_level(count)
                    color = self.COLORS[level]
                    
                    # Draw square
                    draw.rectangle(
                        [x, y, x + self.GRID_SIZE, y + self.GRID_SIZE],
                        fill=color,
                        outline=self.BORDER_COLOR,
                        width=1
                    )
            
            # Draw legend
            legend_y = img_height - 80
            legend_x = 50
            
            draw.text((legend_x, legend_y), "Less", fill=self.LABEL_COLOR, font=label_font)
            
            for level in range(5):
                box_x = legend_x + 50 + level * 30
                color = self.COLORS[level]
                draw.rectangle(
                    [box_x, legend_y - 5, box_x + 15, legend_y + 10],
                    fill=color,
                    outline=self.BORDER_COLOR,
                    width=1
                )
            
            draw.text((box_x + 25, legend_y), "More", fill=self.LABEL_COLOR, font=label_font)
            
            # Draw timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            draw.text((50, img_height - 25), f"Updated: {timestamp}", fill=self.LABEL_COLOR, font=label_font)
            
            # Save image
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
