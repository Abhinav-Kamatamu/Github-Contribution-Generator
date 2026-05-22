# GitHub Contribution Graph Image Generator

Generates a local PNG image of any GitHub user's contribution graph, kept up to date automatically.

Works on Linux.

### Sample Output
![Sample Output](assets/sample.png)

---

## Setup

1. Clone the repo and `cd` into it
2. Create venv for pip: `python3 -m venv venv`
3. Activate venv: `source venv/bin/activate`
4. Install dependencies: `pip3 install requests pillow`
5. Copy the config: `cp .env.example .env` and fill in your details

For image auto-updater,
Run setup: `chmod +x setup.sh && ./setup.sh`

The script runs once on demand. Set `CHECK_INTERVAL` in `.env` to control how often the systemd timer calls it, or skip the timer entirely and call the script manually whenever you like.

Set `DARK_MODE=true` or `DARK_MODE=false` in `.env` to match your preference.


