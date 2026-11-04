import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
import json
import os
import sys
import time
import argparse
import subprocess

DEFAULT_USERNAME = "yudhapakel"
DEFAULT_INTERVAL = 60
DEFAULT_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watcher_state.json")

def load_state(state_file):
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Watcher] Warning reading state file: {e}")
    return {}

def save_state(state_file, state):
    try:
        tmp_file = f"{state_file}.tmp"
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp_file, state_file)
    except Exception as e:
        print(f"[Watcher] Warning saving state file: {e}")

def check_feed(username, last_etag=None):
    url = f"https://github.com/{username}.atom"
    headers = {
        "User-Agent": "github-streak-watcher/1.0",
        "Accept": "application/atom+xml, text/xml"
    }
    if last_etag:
        headers["If-None-Match"] = last_etag

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            etag = resp.headers.get("ETag")
            body = resp.read().decode("utf-8")
            return 200, etag, body
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, last_etag, None
        print(f"[Watcher] HTTP error fetching feed: {e.code} {e.reason}")
        return e.code, last_etag, None
    except Exception as e:
        print(f"[Watcher] Connection error: {e}")
        return None, last_etag, None

def parse_events(xml_data):
    try:
        root = ET.fromstring(xml_data)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        events = []
        for entry in root.findall("atom:entry", ns):
            eid_elem = entry.find("atom:id", ns)
            title_elem = entry.find("atom:title", ns)
            updated_elem = entry.find("atom:updated", ns)
            if eid_elem is not None and title_elem is not None:
                eid = eid_elem.text.strip() if eid_elem.text else ""
                title = title_elem.text.strip() if title_elem.text else ""
                updated = updated_elem.text.strip() if updated_elem is not None and updated_elem.text else ""
                events.append({
                    "id": eid,
                    "title": title,
                    "updated": updated,
                    "is_push": "push" in eid or "pushed" in title.lower() or "created a branch" in title.lower(),
                    "is_contrib": "push" in eid or "pushed" in title.lower() or "pr_" in eid or "contributed" in title.lower()
                })
        return events
    except Exception as e:
        print(f"[Watcher] XML parsing error: {e}")
        return []

def trigger_generator(script_path):
    print("[Watcher] Triggering generator.py update...")
    try:
        cmd = [sys.executable, script_path]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(res.stdout.strip())
        print("[Watcher] Generator completed successfully.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[Watcher] Generator failed: {e.stderr}")
        return False
    except Exception as e:
        print(f"[Watcher] Error running generator: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Real-time smart GitHub activity watcher for streak generation.")
    parser.add_argument("-u", "--username", default=DEFAULT_USERNAME, help=f"Target username (default: {DEFAULT_USERNAME})")
    parser.add_argument("-i", "--interval", type=int, default=DEFAULT_INTERVAL, help=f"Polling interval in seconds (default: {DEFAULT_INTERVAL})")
    parser.add_argument("-s", "--state", default=DEFAULT_STATE_FILE, help=f"State file path (default: {DEFAULT_STATE_FILE})")
    parser.add_argument("--once", action="store_true", help="Run once and exit instead of loop daemon")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    generator_script = os.path.join(base_dir, "generator.py")

    print(f"[Watcher] Starting GitHub Activity Watcher for '{args.username}' (Interval: {args.interval}s)")
    state = load_state(args.state)
    last_etag = state.get("etag")
    last_event_id = state.get("last_event_id")

    # If first run without saved event, initialize state without false trigger
    if not last_event_id:
        status, etag, body = check_feed(args.username)
        if status == 200 and body:
            events = parse_events(body)
            if events:
                last_event_id = events[0]["id"]
                last_etag = etag
                save_state(args.state, {"etag": last_etag, "last_event_id": last_event_id, "title": events[0]["title"]})
                print(f"[Watcher] Initialized baseline state at event: {last_event_id} ({events[0]['title']})")
        if args.once:
            return

    while True:
        try:
            status, etag, body = check_feed(args.username, last_etag)
            if status == 200 and body:
                events = parse_events(body)
                if events:
                    top_event = events[0]
                    top_id = top_event["id"]
                    
                    if top_id != last_event_id:
                        print(f"[Watcher] New activity detected: {top_event['title']} ({top_id})")
                        # Run generator
                        trigger_generator(generator_script)
                        last_event_id = top_id
                        last_etag = etag
                        save_state(args.state, {
                            "etag": last_etag,
                            "last_event_id": last_event_id,
                            "title": top_event["title"],
                            "updated_at": top_event["updated"]
                        })
                    else:
                        last_etag = etag
                        save_state(args.state, {
                            "etag": last_etag,
                            "last_event_id": last_event_id,
                            "title": top_event["title"]
                        })
            elif status == 304:
                # Cache valid, no changes on GitHub
                pass

        except Exception as e:
            print(f"[Watcher] Loop exception: {e}")

        if args.once:
            break

        time.sleep(args.interval)

if __name__ == "__main__":
    main()
