import urllib.request
import re
import os
import json
import argparse
from datetime import datetime, date, timedelta

DEFAULT_USERNAME = "yudhapakel"
DEFAULT_START_YEAR = 2023
DEFAULT_OUTPUT_PATH = "/home/yudha/portfolio/streak.svg"
DEFAULT_CACHE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history_cache.json")

def fetch_year_html(username, year):
    url = f"https://github.com/users/{username}/contributions?from={year}-01-01&to={year}-12-31"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8")

def parse_year_html(html):
    tds = re.findall(r'<td[^>]+data-date="(\d{4}-\d{2}-\d{2})"[^>]+id="([^"]+)"', html)
    tips = re.findall(r'<tool-tip[^>]+for="([^"]+)"[^>]*>(.*?)</tool-tip>', html, re.DOTALL)
    tip_map = {k: v.strip() for k, v in tips}

    res = {}
    for dt, cid in tds:
        t = tip_map.get(cid, "")
        m = re.search(r"(\d+)\s+contribution", t)
        cnt = int(m.group(1)) if m else 0
        res[dt] = cnt
    return res

def get_all_contributions(username, start_year, cache_path):
    now = datetime.now()
    current_year = now.year

    cached_data = {}
    if cache_path and os.path.exists(cache_path):
        try:
            with open(cache_path, "r") as f:
                cached_data = json.load(f)
        except Exception as e:
            print("Warning: failed to read cache:", e)

    all_contributions = {}

    for yr in range(start_year, current_year + 1):
        yr_str = str(yr)
        # Past completed years can be cached permanently
        if yr < current_year and yr_str in cached_data:
            all_contributions.update(cached_data[yr_str])
        else:
            print(f"Fetching data for year {yr} ({username})...")
            html = fetch_year_html(username, yr)
            yr_data = parse_year_html(html)
            all_contributions.update(yr_data)
            if yr < current_year:
                cached_data[yr_str] = yr_data

    # Save cache for past years
    if cache_path:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
            with open(cache_path, "w") as f:
                json.dump(cached_data, f)
        except Exception as e:
            print("Warning: failed to write cache:", e)

    return all_contributions

def calculate_stats(contributions):
    if not contributions:
        return 0, 0, 0, "", "", ""

    sorted_dates = sorted(contributions.keys())
    total_contribs = sum(contributions.values())

    def fmt_range(start_str, end_str):
        if not start_str or not end_str:
            return ""
        s = datetime.strptime(start_str, "%Y-%m-%d")
        e = datetime.strptime(end_str, "%Y-%m-%d")
        if s.year == e.year:
            return f"{s.strftime('%b %d')} - {e.strftime('%b %d, %Y')}"
        return f"{s.strftime('%b %d, %Y')} - {e.strftime('%b %d, %Y')}"

    # Calculate longest streak all time
    longest_streak = 0
    longest_start = None
    longest_end = None
    
    cur_temp_streak = 0
    cur_temp_start = None

    for d_str in sorted_dates:
        cnt = contributions[d_str]
        if cnt > 0:
            if cur_temp_streak == 0:
                cur_temp_start = d_str
            cur_temp_streak += 1
            if cur_temp_streak > longest_streak:
                longest_streak = cur_temp_streak
                longest_start = cur_temp_start
                longest_end = d_str
        else:
            cur_temp_streak = 0
            cur_temp_start = None

    # Calculate current streak
    today_str = datetime.now().strftime("%Y-%m-%d")
    yesterday_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    current_streak = 0
    current_start = None
    current_end = None

    anchor_date = None
    if contributions.get(today_str, 0) > 0:
        anchor_date = today_str
    elif contributions.get(yesterday_str, 0) > 0:
        anchor_date = yesterday_str

    if anchor_date:
        current_end = anchor_date
        check_dt = datetime.strptime(anchor_date, "%Y-%m-%d")
        while True:
            d_key = check_dt.strftime("%Y-%m-%d")
            if contributions.get(d_key, 0) > 0:
                current_streak += 1
                current_start = d_key
                check_dt -= timedelta(days=1)
            else:
                break

    # Date ranges
    first_contrib_date = next((d for d in sorted_dates if contributions[d] > 0), sorted_dates[0])
    s_dt = datetime.strptime(first_contrib_date, "%Y-%m-%d")
    total_range = f"{s_dt.strftime('%b %Y')} - Present"
    current_range = fmt_range(current_start, current_end) if current_streak > 0 else "No active streak"
    longest_range = fmt_range(longest_start, longest_end) if longest_streak > 0 else "None"

    return total_contribs, current_streak, longest_streak, total_range, current_range, longest_range

def generate_svg(total, current, longest, total_range, current_range, longest_range, username=DEFAULT_USERNAME):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M UTC")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 195" width="495" height="195">
  <defs>
    <style>
      .bg {{ fill: #0d1117; stroke: #30363d; stroke-width: 1px; rx: 10px; }}
      .title {{ font-family: ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, monospace; font-size: 13px; font-weight: 600; fill: #39d353; }}
      .stat-num {{ font-family: ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, monospace; font-size: 26px; font-weight: 700; fill: #ffffff; text-anchor: middle; }}
      .stat-label {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 600; fill: #39d353; text-anchor: middle; }}
      .stat-sub {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 11px; fill: #8b949e; text-anchor: middle; }}
      .divider {{ stroke: #21262d; stroke-width: 1px; }}
      .footer {{ font-family: ui-monospace, monospace; font-size: 10px; fill: #484f58; text-anchor: middle; }}
      .pulse {{ fill: #39d353; animation: pulse 2s infinite; }}
      @keyframes pulse {{
        0% {{ opacity: 0.4; }}
        50% {{ opacity: 1; }}
        100% {{ opacity: 0.4; }}
      }}
    </style>
  </defs>

  <!-- Card Background -->
  <rect width="493" height="193" x="1" y="1" class="bg" />

  <!-- Terminal Header Bar -->
  <circle cx="24" cy="22" r="4" fill="#fa7970" />
  <circle cx="38" cy="22" r="4" fill="#faa356" />
  <circle cx="52" cy="22" r="4" fill="#39d353" />
  <text x="70" y="26" class="title">streak@homelab:~$ git streak {username} --all-time</text>

  <!-- Dividers between 3 columns -->
  <line x1="165" y1="52" x2="165" y2="152" class="divider" />
  <line x1="330" y1="52" x2="330" y2="152" class="divider" />

  <!-- Column 1: Total Contributions -->
  <g transform="translate(82, 0)">
    <text x="0" y="90" class="stat-num">{total}</text>
    <text x="0" y="112" class="stat-label">Total Contributions</text>
    <text x="0" y="132" class="stat-sub">{total_range}</text>
  </g>

  <!-- Column 2: Current Streak (Hero) -->
  <g transform="translate(247, 0)">
    <text x="0" y="90" class="stat-num" style="fill: #39d353;">{current} <tspan font-size="16">DAYS</tspan></text>
    <text x="0" y="112" class="stat-label" style="fill: #56d364;">Current Streak</text>
    <text x="0" y="132" class="stat-sub">{current_range}</text>
  </g>

  <!-- Column 3: Longest Streak -->
  <g transform="translate(412, 0)">
    <text x="0" y="90" class="stat-num">{longest} <tspan font-size="16">DAYS</tspan></text>
    <text x="0" y="112" class="stat-label">Longest Streak</text>
    <text x="0" y="132" class="stat-sub">{longest_range}</text>
  </g>

  <!-- Footer bar -->
  <text x="247" y="174" class="footer">[ served live from homelab via tailscale funnel • {now_str} ]</text>
</svg>
"""
    return svg

def main():
    parser = argparse.ArgumentParser(
        description="Zero-token, self-hosted GitHub contribution streak SVG generator for homelabs."
    )
    parser.add_argument(
        "-u", "--username",
        default=DEFAULT_USERNAME,
        help=f"Target GitHub username (default: {DEFAULT_USERNAME})"
    )
    parser.add_argument(
        "-y", "--start-year",
        type=int,
        default=DEFAULT_START_YEAR,
        help=f"Initial year to fetch contributions from (default: {DEFAULT_START_YEAR})"
    )
    parser.add_argument(
        "-o", "--output",
        default=DEFAULT_OUTPUT_PATH,
        help=f"Path to write generated SVG file (default: {DEFAULT_OUTPUT_PATH})"
    )
    parser.add_argument(
        "-c", "--cache",
        default=DEFAULT_CACHE_PATH,
        help=f"Path to JSON history cache file (default: {DEFAULT_CACHE_PATH})"
    )

    args = parser.parse_args()

    print(f"Fetching all-time contributions for {args.username} from {args.start_year}...")
    contributions = get_all_contributions(args.username, args.start_year, args.cache)
    total, current, longest, total_range, current_range, longest_range = calculate_stats(contributions)
    print(f"Stats: Total={total} ({total_range}), Current={current} ({current_range}), Longest={longest} ({longest_range})")
    svg = generate_svg(total, current, longest, total_range, current_range, longest_range, username=args.username)
    
    output_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(output_dir, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"SVG written to {args.output}")

if __name__ == "__main__":
    main()
