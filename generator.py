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
        if yr < current_year and yr_str in cached_data:
            all_contributions.update(cached_data[yr_str])
        else:
            print(f"Fetching data for year {yr} ({username})...")
            html = fetch_year_html(username, yr)
            yr_data = parse_year_html(html)
            all_contributions.update(yr_data)
            if yr < current_year:
                cached_data[yr_str] = yr_data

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
        return {
            "total_all": 0,
            "total_year": 0,
            "current_streak": 0,
            "longest_streak": 0,
            "total_range": "",
            "current_range": "",
            "longest_range": "",
            "active_today": False,
            "current_year": datetime.now().year,
            "year_breakdown": {},
            "month_contribs": 0,
            "month_name": "",
            "daily_avg": 0.0,
            "active_days_year": 0,
            "active_rate_year": 0.0,
        }

    sorted_dates = sorted(contributions.keys())
    total_contribs = sum(contributions.values())

    now = datetime.now()
    current_year = now.year
    total_this_year = sum(v for k, v in contributions.items() if k.startswith(str(current_year)))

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
    today_str = now.strftime("%Y-%m-%d")
    yesterday_str = (now - timedelta(days=1)).strftime("%Y-%m-%d")

    active_today = contributions.get(today_str, 0) > 0

    current_streak = 0
    current_start = None
    current_end = None

    anchor_date = None
    if active_today:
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

    first_contrib_date = next((d for d in sorted_dates if contributions[d] > 0), sorted_dates[0])
    s_dt = datetime.strptime(first_contrib_date, "%Y-%m-%d")
    total_range = f"{s_dt.strftime('%b %Y')} - Present"
    current_range = fmt_range(current_start, current_end) if current_streak > 0 else "No active streak"
    longest_range = fmt_range(longest_start, longest_end) if longest_streak > 0 else "None"

    # Year Breakdown
    years = sorted(list(set(k[:4] for k in contributions.keys())))
    year_breakdown = {yr: sum(v for k, v in contributions.items() if k.startswith(yr)) for yr in years}

    # Month & Velocity Telemetry
    month_str = now.strftime("%Y-%m")
    month_name = now.strftime("%b %Y")
    month_contribs = sum(v for k, v in contributions.items() if k.startswith(month_str))

    day_of_year = now.timetuple().tm_yday
    active_days_year = sum(1 for k, v in contributions.items() if k.startswith(str(current_year)) and v > 0)
    active_rate_year = (active_days_year / day_of_year * 100.0) if day_of_year > 0 else 0.0
    daily_avg = (total_this_year / day_of_year) if day_of_year > 0 else 0.0

    return {
        "total_all": total_contribs,
        "total_year": total_this_year,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_range": total_range,
        "current_range": current_range,
        "longest_range": longest_range,
        "active_today": active_today,
        "current_year": current_year,
        "year_breakdown": year_breakdown,
        "month_contribs": month_contribs,
        "month_name": month_name,
        "daily_avg": daily_avg,
        "active_days_year": active_days_year,
        "active_rate_year": active_rate_year,
    }

def generate_svg(stats, username=DEFAULT_USERNAME):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M UTC")

    total_all = f"{stats['total_all']:,}"
    total_year = f"{stats['total_year']:,}"
    current = stats["current_streak"]
    longest = stats["longest_streak"]
    total_range = stats["total_range"]
    current_range = stats["current_range"]
    longest_range = stats["longest_range"]
    current_year = stats["current_year"]
    active_today = stats["active_today"]

    # Status badge config
    if active_today:
        badge_bg = "rgba(57, 211, 83, 0.15)"
        badge_border = "#39d353"
        badge_dot = "#39d353"
        badge_text = "STREAK SECURED"
        dot_class = "pulse"
    else:
        badge_bg = "rgba(240, 136, 62, 0.15)"
        badge_border = "#f0883e"
        badge_dot = "#f0883e"
        badge_text = "PENDING TODAY"
        dot_class = "blink"

    # Year Breakdown Bar Calculations
    yb = stats["year_breakdown"]
    max_val = max(yb.values()) if yb and max(yb.values()) > 0 else 1
    years_sorted = sorted(yb.keys())
    
    # Progress bars layout (230px max width for bar)
    bar_rows_svg = []
    base_y = 205
    for idx, yr in enumerate(years_sorted):
        cnt = yb[yr]
        fill_ratio = cnt / max_val
        bar_w = max(4, int(fill_ratio * 190))
        y_pos = base_y + (idx * 20)
        is_curr = (yr == str(current_year))
        bar_color = "#39d353" if is_curr else "#30363d"
        txt_color = "#ffffff" if is_curr else "#8b949e"
        
        row = f"""
        <text x="24" y="{y_pos + 10}" class="grid-year-label">{yr}</text>
        <rect x="68" y="{y_pos + 1}" width="190" height="11" rx="3" fill="#161b22" />
        <rect x="68" y="{y_pos + 1}" width="{bar_w}" height="11" rx="3" fill="{bar_color}" />
        <text x="265" y="{y_pos + 10}" class="grid-cnt-label" fill="{txt_color}">{cnt}</text>
        """
        bar_rows_svg.append(row)

    year_bars_joined = "\n".join(bar_rows_svg)

    # Velocity / Consistency metrics (Right side of bottom section)
    m_name = stats["month_name"]
    m_cnt = stats["month_contribs"]
    d_avg = f"{stats['daily_avg']:.2f}"
    act_days = stats["active_days_year"]
    act_rate = f"{stats['active_rate_year']:.1f}%"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 530 325" width="530" height="325">
  <defs>
    <style>
      .bg {{ fill: #0d1117; stroke: #30363d; stroke-width: 1.5px; rx: 12px; }}
      .title {{ font-family: ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, monospace; font-size: 12px; font-weight: 600; fill: #8b949e; }}
      .user-highlight {{ fill: #58a6ff; font-weight: 700; }}
      
      .stat-num {{ font-family: ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, monospace; font-size: 25px; font-weight: 700; fill: #ffffff; text-anchor: middle; }}
      .stat-num-sub {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 500; fill: #7d8590; }}
      .stat-label {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 11.5px; font-weight: 600; fill: #39d353; text-anchor: middle; text-transform: uppercase; letter-spacing: 0.5px; }}
      .stat-sub {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-size: 11px; fill: #8b949e; text-anchor: middle; }}
      
      .section-hdr {{ font-family: ui-monospace, 'Cascadia Code', Menlo, monospace; font-size: 11px; font-weight: 600; fill: #7d8590; text-transform: uppercase; letter-spacing: 0.5px; }}
      .grid-year-label {{ font-family: ui-monospace, 'Cascadia Code', monospace; font-size: 11px; fill: #8b949e; font-weight: 600; }}
      .grid-cnt-label {{ font-family: ui-monospace, 'Cascadia Code', monospace; font-size: 11px; font-weight: 600; }}
      
      .metric-box {{ fill: #161b22; stroke: #21262d; stroke-width: 1px; rx: 6px; }}
      .metric-title {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; font-size: 10.5px; fill: #8b949e; }}
      .metric-val {{ font-family: ui-monospace, 'Cascadia Code', monospace; font-size: 14px; font-weight: 700; fill: #ffffff; }}
      .metric-sub {{ font-family: ui-monospace, monospace; font-size: 10px; fill: #58a6ff; }}
      
      .divider {{ stroke: #21262d; stroke-width: 1px; }}
      .footer {{ font-family: ui-monospace, 'Cascadia Code', Menlo, monospace; font-size: 10px; fill: #484f58; text-anchor: middle; }}
      
      .badge-bg {{ fill: {badge_bg}; stroke: {badge_border}; stroke-width: 1px; rx: 10px; }}
      .badge-text {{ font-family: ui-monospace, monospace; font-size: 9.5px; font-weight: 700; fill: {badge_dot}; letter-spacing: 0.5px; }}
      
      .pulse {{ fill: #39d353; animation: pulse 2s infinite; }}
      .blink {{ fill: #f0883e; animation: blink 1.5s infinite; }}
      @keyframes pulse {{
        0% {{ opacity: 0.4; }}
        50% {{ opacity: 1; }}
        100% {{ opacity: 0.4; }}
      }}
      @keyframes blink {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.3; }}
      }}
    </style>
  </defs>

  <!-- Card Background -->
  <rect width="528" height="323" x="1" y="1" class="bg" />

  <!-- Terminal Header Bar -->
  <circle cx="22" cy="22" r="4" fill="#fa7970" />
  <circle cx="36" cy="22" r="4" fill="#faa356" />
  <circle cx="50" cy="22" r="4" fill="#39d353" />
  <text x="68" y="26" class="title">git streak --user <tspan class="user-highlight">{username}</tspan></text>

  <!-- Status Badge (Pojok Kanan Atas) -->
  <g transform="translate(385, 12)">
    <rect width="130" height="20" class="badge-bg" />
    <circle cx="12" cy="10" r="3.5" class="{dot_class}" fill="{badge_dot}" />
    <text x="22" y="13.5" class="badge-text">{badge_text}</text>
  </g>

  <!-- Dividers between 3 Top Columns -->
  <line x1="175" y1="50" x2="175" y2="155" class="divider" />
  <line x1="355" y1="50" x2="355" y2="155" class="divider" />

  <!-- Column 1: Contributions (All-Time + Current Year) -->
  <g transform="translate(88, 0)">
    <text x="0" y="85" class="stat-num">{total_all}</text>
    <text x="0" y="104" class="stat-label">Contributions</text>
    <text x="0" y="122" class="stat-sub">{total_range}</text>
    <text x="0" y="142" class="stat-num-sub" text-anchor="middle"><tspan fill="#58a6ff" font-weight="600">{total_year}</tspan> in {current_year}</text>
  </g>

  <!-- Column 2: Current Streak (Hero) -->
  <g transform="translate(265, 0)">
    <text x="0" y="85" class="stat-num" style="fill: #39d353;">{current} <tspan font-size="15" fill="#7ee787">DAYS</tspan></text>
    <text x="0" y="104" class="stat-label" style="fill: #56d364;">Current Streak</text>
    <text x="0" y="122" class="stat-sub">{current_range}</text>
    <text x="0" y="142" class="stat-num-sub" text-anchor="middle"><tspan fill="#39d353" font-weight="600">Active Run</tspan></text>
  </g>

  <!-- Column 3: Longest Streak -->
  <g transform="translate(442, 0)">
    <text x="0" y="85" class="stat-num">{longest} <tspan font-size="15" fill="#8b949e">DAYS</tspan></text>
    <text x="0" y="104" class="stat-label">Longest Streak</text>
    <text x="0" y="122" class="stat-sub">{longest_range}</text>
    <text x="0" y="142" class="stat-num-sub" text-anchor="middle"><tspan fill="#8b949e" font-weight="600">Personal Record</tspan></text>
  </g>

  <!-- Horizontal divider between Top & Lower Sections -->
  <line x1="20" y1="165" x2="510" y2="165" stroke="#21262d" stroke-width="1" />

  <!-- SECTION 2 (LOWER EXPANDED DASHBOARD) -->
  <!-- Left Side: Yearly Growth Trajectory -->
  <text x="24" y="185" class="section-hdr">Yearly Trajectory</text>
  {year_bars_joined}

  <!-- Vertical separator in Lower Section -->
  <line x1="310" y1="175" x2="310" y2="285" stroke="#21262d" stroke-width="1" />

  <!-- Right Side: Velocity & Consistency Telemetry -->
  <text x="325" y="185" class="section-hdr">Consistency Telemetry</text>

  <!-- Metric 1: Monthly Velocity -->
  <g transform="translate(325, 196)">
    <rect width="185" height="38" class="metric-box" />
    <text x="12" y="16" class="metric-title">{m_name} Velocity</text>
    <text x="12" y="32" class="metric-val">{m_cnt} <tspan class="metric-sub">contribs</tspan></text>
  </g>

  <!-- Metric 2: Active Consistency Rate & Daily Average -->
  <g transform="translate(325, 242)">
    <rect width="185" height="38" class="metric-box" />
    <text x="12" y="16" class="metric-title">Active Rate ({current_year})</text>
    <text x="12" y="32" class="metric-val">{act_rate} <tspan class="metric-sub">({d_avg}/day)</tspan></text>
  </g>

  <!-- Horizontal divider above footer -->
  <line x1="20" y1="295" x2="510" y2="295" stroke="#21262d" stroke-width="0.8" />

  <!-- Homelab Telemetry Footer -->
  <g transform="translate(265, 311)">
    <text x="0" y="0" class="footer">host: homeserver • <tspan fill="#3fb950">tailscale</tspan> funnel • live {now_str}</text>
  </g>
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
    stats = calculate_stats(contributions)
    print(f"Stats: All-Time={stats['total_all']}, {stats['current_year']}={stats['total_year']}, Current={stats['current_streak']}, Longest={stats['longest_streak']}")
    svg = generate_svg(stats, username=args.username)
    
    output_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(output_dir, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"SVG written to {args.output}")

if __name__ == "__main__":
    main()
