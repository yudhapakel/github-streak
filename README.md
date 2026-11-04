# github-streak

A lightweight, zero-token, self-hosted GitHub contribution streak SVG generator designed for homelab and personal server deployments.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg?style=flat-square&logo=python)
![License](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)
![Systemd](https://img.shields.io/badge/Systemd-Timer%20Automation-orange.svg?style=flat-square)
![Tailscale](https://img.shields.io/badge/Tailscale-Funnel%20Ready-informational.svg?style=flat-square)

---

## Overview

Public GitHub streak and stats services frequently experience downtime, third-party rate limiting, or token expiration issues. `github-streak` is built from the ground up for developers who host their own services and want full control over their profile badges.

It scrapes public GitHub contribution calendars directly without consuming personal access tokens, calculates all-time statistical metrics mathematically, caches historical past years permanently to prevent redundant network calls, and outputs a dark terminal-themed SVG badge ready to be served via Tailscale Funnel, Nginx, or any static file server.

---

## Features

- **Zero-Token Scraping:** Fetches public HTML contribution grids directly; no GitHub PAT or OAuth application required.
- **Permanent Multi-Year Caching:** Past years (e.g., 2023–2025) are fetched once and stored in a local JSON cache, making subsequent runs execute in under 1 second.
- **Accurate Mathematical Streaks:**
  - **Total Contributions:** All-time sum across all active years.
  - **Current Streak:** Dynamically anchored to today or yesterday (grace period for in-progress days).
  - **Longest Streak:** True historical longest consecutive daily contribution streak with exact start and end dates.
- **Terminal Clean Theme:** Minimalist SVG layout styled with GitHub Dark colors (`#0d1117`), terminal title bar, and crisp green accents (`#39d353`).
- **Autonomous Homelab Automation:** Bundled systemd user service and timer units for automated scheduled generation every 30 minutes.

---

## Architecture & Data Flow

```text
+-----------------------+
| GitHub Public Profile |
|  /users/<user>/contrib|
+-----------+-----------+
            |
            | (HTTP GET / Multi-Year HTML)
            v
+-----------------------+          +-----------------------+
|     generator.py      | <------> |  history_cache.json   |
| (Scraper + Analyzer)  |          | (Permanent Past Years)|
+-----------+-----------+          +-----------------------+
            |
            | (Generates SVG)
            v
+-----------------------+
|  /portfolio/streak.svg|
+-----------+-----------+
            |
            v
+-----------------------+
|   Tailscale Funnel    |  ====> Embedded in GitHub Profile README
|   (Public HTTPS)      |        via Camo CDN
+-----------------------+
```

---

## Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/yudhapakel/github-streak.git
cd github-streak
```

### 2. Configuration
Open `generator.py` and adjust the configuration constants at the top:
```python
USERNAME = "yudhapakel"               # Target GitHub username
START_YEAR = 2023                     # Starting year to track
OUTPUT_PATH = "/path/to/streak.svg"   # Path to output SVG file
CACHE_PATH = "history_cache.json"     # Local history cache path
```

### 3. Usage & CLI Options

Run manually with default options:
```bash
python3 generator.py
```

Or customize via CLI flags:
```bash
python3 generator.py --username yudhapakel --start-year 2023 --output /path/to/streak.svg --cache history_cache.json
```

CLI options:
- `-u, --username`: Target GitHub username (default: `yudhapakel`)
- `-y, --start-year`: Initial year to fetch contributions from (default: `2023`)
- `-o, --output`: Path to write generated SVG file (default: `/home/yudha/portfolio/streak.svg`)
- `-c, --cache`: Path to JSON history cache file (default: `history_cache.json`)

Output:
```text
Fetching all-time contributions for yudhapakel from 2023...
Fetching data for year 2026 (yudhapakel)...
Stats: Total=545 (Oct 2023 - Present), Current=5 (Oct 31 - Nov 04, 2026), Longest=12 (Dec 05 - Dec 16, 2024)
SVG written to /home/yudha/portfolio/streak.svg
```

---

## Systemd Automation (Linux / Homelab)

To ensure your streak badge updates automatically without manual intervention, configure a user-level systemd timer:

### 1. Copy Service and Timer Units
```bash
mkdir -p ~/.config/systemd/user
cp systemd/github-streak.service ~/.config/systemd/user/
cp systemd/github-streak.timer ~/.config/systemd/user/
```

### 2. Enable and Start the Timer
```bash
systemctl --user daemon-reload
systemctl --user enable --now github-streak.timer
```

### 3. Verify Status
```bash
systemctl --user list-timers | grep github-streak
```

---

## Embedding in Profile README

Once served via your homelab's public endpoint (e.g. Tailscale Funnel or custom domain):

```markdown
<div align="center">
  <img src="https://your-domain.com/streak.svg" alt="GitHub Streak" />
</div>
```

*Tip: When updating SVG assets on GitHub profiles, you can bypass GitHub Camo caching by sending an HTTP `PURGE` request to the Camo URL.*

---

## License

MIT License. See [LICENSE](LICENSE) for details.
