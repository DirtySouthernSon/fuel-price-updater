import json
import os
import re
import urllib.request
from bs4 import BeautifulSoup

GIST_ID = "6f879ed6efd9d881c5bfec5625c01d0f"
GIST_FILENAME = "diesel_prices.json"
GIST_TOKEN = os.environ["GIST_TOKEN"]
AAA_URL = "https://aaa.com"

CONTIGUOUS_STATES = {
    "Alabama", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
    "Delaware", "Florida", "Georgia", "Idaho", "Illinois", "Indiana", "Iowa",
    "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts",
    "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska",
    "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
    "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming"
}

def fetch_aaa_diesel_prices():
    req = urllib.request.Request(
        AAA_URL,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        html = response.read().decode("utf-8")

    soup = BeautifulSoup(html, "html.parser")
    prices = {}

    for row in soup.select("table tr"):
        cols = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if len(cols) >= 5:
            state_name = cols[0]
            if state_name in CONTIGUOUS_STATES:
                diesel_match = re.search(r"\$?(\d+\.\d+)", cols[4])
                if diesel_match:
                    prices[state_name] = round(float(diesel_match.group(1)), 2)

    if len(prices) < 48:
        raise ValueError(f"Expected 48 states, only parsed {len(prices)}")

    return dict(sorted(prices.items()))

def update_gist(prices_dict):
    url = f"https://github.com{GIST_ID}"
    payload = {
        "files": {
            GIST_FILENAME: {
                "content": json.dumps(prices_dict, indent=2)
            }
        }
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="PATCH",
        headers={
            "Authorization": f"token {GIST_TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        if res.status != 200:
            raise RuntimeError(f"GitHub API returned status {res.status}")
        print("Successfully updated Gist with latest AAA diesel prices!")

if __name__ == "__main__":
    latest_prices = fetch_aaa_diesel_prices()
    update_gist(latest_prices)
