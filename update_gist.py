import json
import re
import requests
from bs4 import BeautifulSoup

EIA_DIESEL_URL = "https://" + "www.eia.gov" + "/dnav/pet/pet_pri_gnd_a_epd2d_pte_dpgal_w.htm"

STATE_TO_EIA_REGION = {
    "Connecticut": "New England", "Maine": "New England", "Massachusetts": "New England",
    "New Hampshire": "New England", "Rhode Island": "New England", "Vermont": "New England",
    "Delaware": "Central Atlantic", "Maryland": "Central Atlantic", "New Jersey": "Central Atlantic",
    "New York": "Central Atlantic", "Pennsylvania": "Central Atlantic",
    "Florida": "Lower Atlantic", "Georgia": "Lower Atlantic", "North Carolina": "Lower Atlantic",
    "South Carolina": "Lower Atlantic", "Virginia": "Lower Atlantic", "West Virginia": "Lower Atlantic",
    "Illinois": "Midwest", "Indiana": "Midwest", "Iowa": "Midwest", "Kansas": "Midwest",
    "Kentucky": "Midwest", "Michigan": "Midwest", "Minnesota": "Midwest", "Missouri": "Midwest",
    "Nebraska": "Midwest", "North Dakota": "Midwest", "Ohio": "Midwest", "Oklahoma": "Midwest",
    "South Dakota": "Midwest", "Tennessee": "Midwest", "Wisconsin": "Midwest",
    "Alabama": "Gulf Coast", "Arkansas": "Gulf Coast", "Louisiana": "Gulf Coast",
    "Mississippi": "Gulf Coast", "New Mexico": "Gulf Coast", "Texas": "Gulf Coast",
    "Colorado": "Rocky Mountain", "Idaho": "Rocky Mountain", "Montana": "Rocky Mountain",
    "Utah": "Rocky Mountain", "Wyoming": "Rocky Mountain",
    "Arizona": "West Coast", "California": "California", "Nevada": "West Coast",
    "Oregon": "West Coast", "Washington": "West Coast",
}

TARGET_REGIONS = [
    "New England", "Central Atlantic", "Lower Atlantic", "Midwest",
    "Gulf Coast", "Rocky Mountain", "West Coast", "California",
]

def fetch_eia_diesel_prices():
    res = requests.get(EIA_DIESEL_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    res.raise_for_status()

    soup = BeautifulSoup(res.text, "html.parser")
    regional_prices = {}

    for row in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
        if not cells:
            continue
        first_cell = cells[0]
        row_text = " ".join(cells)

        for region in TARGET_REGIONS:
            if region in first_cell and "less California" not in first_cell:
                nums = re.findall(r"\b\d+\.\d{3}\b", row_text)
                if nums:
                    regional_prices[region] = round(float(nums[-1]), 2)

    state_prices = {}
    for state, region in STATE_TO_EIA_REGION.items():
        if region not in regional_prices:
            raise ValueError(f"Missing EIA price for region '{region}'")
        state_prices[state] = regional_prices[region]

    return dict(sorted(state_prices.items()))

if __name__ == "__main__":
    latest_prices = fetch_eia_diesel_prices()
    with open("diesel_prices.json", "w", encoding="utf-8") as f:
        json.dump(latest_prices, f, indent=2)
    print("Successfully saved diesel_prices.json!")
