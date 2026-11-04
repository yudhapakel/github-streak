# github-streak

A lightweight, zero-token, self-hosted GitHub contribution streak SVG generator designed for homelab and personal server deployments.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg?style=flat-square&logo=python)
![License](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)
![Systemd](https://img.shields.io/badge/Systemd-Timer%20&%20Event%20Watcher-orange.svg?style=flat-square)
![Tailscale](https://img.shields.io/badge/Tailscale-Funnel%20Ready-informational.svg?style=flat-square)

---

## Overview

Public GitHub streak and stats services frequently experience downtime, third-party rate limiting, or token expiration issues. `github-streak` is built from the ground up for developers who host their own services and want full control over their profile badges.

It scrapes public GitHub contribution calendars directly without consuming personal access tokens, calculates all-time statistical metrics mathematically, caches historical past years permanently to prevent redundant network calls, and outputs a dark terminal-themed SVG badge ready to be served via Tailscale Funnel, Nginx, or any static file server.

---

## Features

- **Zero-Token Scraping:** Fetches public HTML contribution grids directly; no GitHub PAT or OAuth application required.
- **Dual Triggering Architecture:**
  - **Periodic Safety Net:** Runs on a systemd timer (default: every 30 minutes) for reconciliation and midnight UTC rollovers.
  - **Smart Activity Watcher:** Lightweight daemon (`watcher.py`) checking GitHub's public Atom feed every 60s using HTTP conditional headers (`If-None-Match` / ETag `304 Not Modified`). Generates an immediate update whenever new git commits or PRs are published.
- **Permanent Multi-Year Caching:** Past years (e.g., 2023–2025) are fetched once and stored in a local JSON cache, making subsequent runs execute in under 1 second.
- **Accurate Mathematical Streaks:**
  - **Total Contributions:** All-time sum across all active years.
  - **Current Streak:** Dynamically anchored to today or yesterday (grace period for in-progress days).
  - **Longest Streak:** True historical longest consecutive daily contribution streak with exact start and end dates.
- **Terminal Clean Theme:** Minimalist SVG layout styled with GitHub Dark colors (`#0d1117`), terminal title bar, and crisp green accents (`#39d353`).

---

## Architecture & Data Flow

```text
+-----------------------+           +-----------------------+
|  GitHub Activity Feed |           |  GitHub Contributions |
| (Atom Feed with ETag) |           |  (Public Profile HTML)|
+-----------+-----------+           +-----------+-----------+
            |                                   |
            | (Push/PR Detected)                | (Yearly Data)
            v                                   v
+-----------------------+           +-----------------------+
|      watcher.py       | ========> |     generator.py      | <----> [ history_cache.json ]
| (Smart Event Watcher) | (Trigger) | (Scraper + Analyzer)  |
+-----------------------+           +-----------+-----------+
                                                |
                                                v
                                    +-----------------------+
                                    |  /portfolio/streak.svg|
                                    +-----------+-----------+
                                                |
                                                v
+-----------------------+           +-----------------------+
|  Tailscale Funnel     | <======== |   Local HTTP Server   |
| (Public HTTPS Camo)   |           |    (Port 8080)        |
+-----------------------+           +-----------------------+
```

---

## Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/yudhapakel/github-streak.git
cd github-streak
```

### 2. Manual Run via CLI
```bash
python3 generator.py
```

CLI options:
- `-u, --username`: Target GitHub username (default: `yudhapakel`)
- `-y, --start-year`: Initial year to fetch contributions from (default: `2023`)
- `-o, --output`: Path to write generated SVG file (default: `/home/yudha/portfolio/streak.svg`)
- `-c, --cache`: Path to JSON history cache file (default: `history_cache.json`)

---

## Dual Automation Setup (Systemd User Units)

To set up both the **30-minute safety-net timer** and the **real-time smart activity watcher**:

### 1. Copy Service and Timer Units
```bash
mkdir -p ~/.config/systemd/user
cp systemd/github-streak.service ~/.config/systemd/user/
cp systemd/github-streak.timer ~/.config/systemd/user/
cp systemd/github-streak-watcher.service ~/.config/systemd/user/
```

### 2. Enable and Start Services
```bash
systemctl --user daemon-reload
systemctl --user enable --now github-streak.timer
systemctl --user enable --now github-streak-watcher.service
```

### 3. Verify Status
```bash
systemctl --user status github-streak.timer
systemctl --user status github-streak-watcher.service
```

---

## Embedding in Profile README

Once served via your homelab's public endpoint (e.g. Tailscale Funnel or custom domain):

```markdown
<div align="center">
  <img src="https://your-domain.com/streak.svg" alt="GitHub Streak" />
</div>
```

---

## License

MIT License. See [LICENSE](LICENSE) for details.
