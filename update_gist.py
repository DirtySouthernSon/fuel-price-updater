import json
import os
import re
import requests
from bs4 import BeautifulSoup

GIST_ID = "6f879ed6efd9d881c5bfec5625c01d0f"
GIST_FILENAME = "diesel_prices.json"
GIST_TOKEN = os.environ["GIST_TOKEN"]

# Construct URLs safely so they never truncate
EIA_PAGE_URL = "https://" + "www.eia.gov/petroleum/gasdiesel/"
GIST_API_URL = "https://" + "https://github.com" + GIST_ID

# Official EIA PADD Region mapping for all 48 contiguous states
STATE_TO_EIA_REGION = {
    # New England (PADD 1A)
    "Connecticut": "New England",
    "Maine": "New England",
    "Massachusetts": "New England",
    "New Hampshire": "New England",
    "Rhode Island": "New England",
    "Vermont": "New England",
    # Central Atlantic (PADD 1B)
    "Delaware": "Central Atlantic",
    "Maryland": "Central Atlantic",
    "New Jersey": "Central Atlantic",
    "New York": "Central Atlantic",
    "Pennsylvania": "Central Atlantic",
    # Lower Atlantic (PADD 1C)
    "Florida": "Lower Atlantic",
    "Georgia": "Lower Atlantic",
    "North Carolina": "Lower Atlantic",
    "South Carolina": "Lower Atlantic",
    "Virginia": "Lower Atlantic",
    "West Virginia": "Lower Atlantic",
    # Midwest (PADD 2)
    "Illinois": "Midwest",
    "Indiana": "Midwest",
    "Iowa": "Midwest",
    "Kansas": "Midwest",
    "Kentucky": "Midwest",
    "Michigan": "Midwest",
    "Minnesota": "Midwest",
    "Missouri": "Midwest",
    "Nebraska": "Midwest",
    "North Dakota": "Midwest",
    "Ohio": "Midwest",
    "Oklahoma": "Midwest",
    "South Dakota": "Midwest",
    "Tennessee": "Midwest",
    "Wisconsin": "Midwest",
    # Gulf Coast (PADD 3)
    "Alabama": "Gulf Coast",
    "Arkansas": "Gulf Coast",
    "Louisiana": "Gulf Coast",
    "Mississippi": "Gulf Coast",
    "New Mexico": "Gulf Coast",
    "Texas": "Gulf Coast",
    # Rocky Mountain (PADD 4)
    "Colorado": "Rocky Mountain",
    "Idaho": "Rocky Mountain",
    "Montana": "Rocky Mountain",
    "Utah": "Rocky Mountain",
    "Wyoming": "Rocky Mountain",
    # West Coast (PADD 5) - California tracked separately by EIA
    "Arizona": "West Coast",
    "California": "California",
    "Nevada": "West Coast",
    "Oregon": "West Coast",
    "Washington": "West Coast",
}

def fetch_eia_diesel_prices():
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(EIA_PAGE_URL, headers=headers, timeout=30)
    res.raise_for_status()

    soup = BeautifulSoup(res.text, "html.parser")
    tables = soup.find_all("table")

    # EIA page has two main tables: Table 0 is Gasoline, Table 1 is Diesel
    if len(tables) < 2:
        raise ValueError(f"Expected at least 2 tables on EIA page, found {len(tables)}")

    diesel_table = tables[1]
    regional_prices = {}

    for row in diesel_table.find_all("tr"):
        cols = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if len(cols) >= 4:
            region_label = cols[0]
            # Column 3 is the most recent weekly price
            price_match = re.search(r"(\d+\.\d+)", cols[3])
            if price_match:
                price_val = round(float(price_match.group(1)), 2)
                for key in [
                    "New England", "Central Atlantic", "Lower Atlantic",
                    "Midwest", "Gulf Coast", "Rocky Mountain", "West Coast"
                ]:
                    if key in region_label and "less California" not in region_label:
                        regional_prices[key] = price_val

    # Fetch California's dedicated EIA diesel series separately
    ca_url = "https://" + "www.eia.gov/dnav/pet/pet_pri_gnd_dcus_sca_w.htm"
    ca_res = requests.get(ca_url, headers=headers, timeout=30)
    if ca_res.status_code == 200:
        ca_soup = BeautifulSoup(ca_res.text, "html.parser")
        for row in ca_soup.find_all("tr"):
            text = row.get_text(" ", strip=True)
            if "Diesel (On-Highway)" in text:
                nums = re.findall(r"\b\d+\.\d{3}\b", text)
                if nums:
                    regional_prices["California"] = round(float(nums[-1]), 2)
                    break

    if "California" not in regional_prices and "West Coast" in regional_prices:
        regional_prices["California"] = regional_prices["West Coast"]

    state_prices = {}
    for state, region in STATE_TO_EIA_REGION.items():
        if region not in regional_prices:
            raise ValueError(f"Missing EIA price for region '{region}' (parsed: {regional_prices})")
        state_prices[state] = regional_prices[region]

    return dict(sorted(state_prices.items()))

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
    print("Successfully updated Gist with official EIA diesel prices!")

if __name__ == "__main__":
    latest_prices = fetch_eia_diesel_prices()
    update_gist(latest_prices)
