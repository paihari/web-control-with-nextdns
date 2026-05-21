import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("NEXTDNS_API_KEY")
PROFILE_ID = os.getenv("NEXTDNS_PROFILE_ID")

BASE = f"https://api.nextdns.io/profiles/{PROFILE_ID}"
HEADERS = {
    "X-Api-Key": API_KEY,
    "Content-Type": "application/json",
}

SERVICE_ID = "youtube"


def request(method, url, **kwargs):
    r = requests.request(method, url, headers=HEADERS, timeout=20, **kwargs)
    if r.status_code == 204 or not r.content:
        r.raise_for_status()
        return None
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data.get("data")


def get_parental_control_services():
    return request("GET", f"{BASE}/parentalControl/services") or []


def set_youtube_blocked(blocked: bool):
    services = get_parental_control_services()
    exists = any(s.get("id") == SERVICE_ID for s in services)

    if exists:
        request(
            "PATCH",
            f"{BASE}/parentalControl/services/{SERVICE_ID}",
            json={"active": blocked},
        )
    else:
        request(
            "POST",
            f"{BASE}/parentalControl/services",
            json={"id": SERVICE_ID, "active": blocked},
        )

    print(f"YouTube blocked = {blocked}")


def fetch_youtube_logs_last_hour():
    params = {
        "from": "-1h",
        "to": "now",
        "search": "youtube",
        "limit": 1000,
        "sort": "asc",
    }

    data = request("GET", f"{BASE}/logs", params=params)

    results = []
    for item in data:
        results.append({
            "time": item.get("timestamp"),
            "domain": item.get("domain"),
            "status": item.get("status"),
            "device": item.get("device", {}).get("name"),
        })

    return results


def grant_youtube_for_one_hour():
    print("Granting YouTube access...")
    set_youtube_blocked(False)

    time.sleep(3000)

    print("Revoking YouTube access...")
    set_youtube_blocked(True)

    logs = fetch_youtube_logs_last_hour()

    print("\nYouTube activity in last hour:")
    for log in logs:
        print(f"{log['time']} | {log['device']} | {log['domain']} | {log['status']}")


if __name__ == "__main__":
    grant_youtube_for_one_hour()
