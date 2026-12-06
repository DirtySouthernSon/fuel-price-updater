import json
import os
import re
import requests
from bs4 import BeautifulSoup

GIST_ID = "6f879ed6efd9d881c5bfec5625c01d0f"
GIST_FILENAME = "diesel_prices.json"
GIST_TOKEN = os.environ["GIST_TOKEN"]

# Full URLs constructed safely so they never truncate
AAA_URL = "https://" + "https://aaa.com"
GIST_API_URL = "https://" + "https://github.com" + GIST_ID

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
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    response = requests.get(AAA_URL, headers=headers, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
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
        raise ValueError(f"Expected 48 states, only parsed {len(prices)} (HTTP {response.status_code})")

    return dict(sorted(prices.items()))

def update_gist(prices_dict):
    payload = {
        "files": {
            GIST_FILENAME: {
                "content": json.dumps(prices_dict, indent=2)
            }
        }
    }
    headers = {
        "Authorization": f"token {GIST_TOKEN}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    }
    res = requests.patch(GIST_API_URL, json=payload, headers=headers, timeout=30)
    res.raise_for_status()
    print("Successfully updated Gist with latest AAA diesel prices!")

if __name__ == "__main__":
    latest_prices = fetch_aaa_diesel_prices()
    update_gist(latest_prices)
