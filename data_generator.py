import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import random

PAGES = ["Home", "Products", "About Us", "Pricing", "Blog", "Contact"]

# Common user journeys from the site map
JOURNEYS = [
    ["Home", "Products", "Pricing", "Contact"],
    ["Home", "Products", "Pricing"],
    ["Home", "About Us", "Blog"],
    ["Home", "About Us"],
    ["Home", "Products"],
    ["Home"],
    ["Products", "Pricing", "Contact"],
]

# Time on page (seconds) — Pricing highest, Contact shortest before exit
TIME_BY_PAGE = {
    "Home": (30, 90),
    "Products": (45, 120),
    "About Us": (40, 100),
    "Pricing": (200, 320),
    "Blog": (60, 150),
    "Contact": (15, 45),
}

# Weight journeys so Products gets most views and Contact ~70% exit rate
JOURNEY_WEIGHTS = [68, 8, 6, 4, 6, 1, 1]


def _messy_page(page: str) -> str:
    """Introduce inconsistent page labels for the cleaner to fix."""
    variants = {
        "Home": ["Home", " home ", "HOME", "home"],
        "Products": ["Products", " products", "PRODUCTS"],
        "About Us": ["About Us", "about us", "About  Us"],
        "Pricing": ["Pricing", " pricing", "PRICING"],
        "Blog": ["Blog", " blog", "BLOG"],
        "Contact": ["Contact", " contact", "CONTACT"],
    }
    return random.choice(variants[page])


def generate_messy_traffic_data(output_path="raw_data.csv", num_sessions=400):
    """Generates website traffic logs with duplicates, missing values, and messy formats."""
    random.seed(42)
    np.random.seed(42)

    rows = []
    event_id = 1
    base_time = datetime(2025, 5, 1, 9, 0, 0)

    for s_idx in range(num_sessions):
        session_id = f"SES-{1000 + s_idx}"
        user_id = f"USR-{random.randint(1, 250)}"
        journey = random.choices(JOURNEYS, weights=JOURNEY_WEIGHTS, k=1)[0]

        session_start = base_time + timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 12),
            minutes=random.randint(0, 59),
        )

        expanded_journey = []
        for page in journey:
            expanded_journey.append(page)
            # Extra Product views mirror high-interest catalog browsing
            if page == "Products" and random.random() < 0.35:
                expanded_journey.append("Products")

        elapsed = 0
        for seq, page in enumerate(expanded_journey, start=1):
            low, high = TIME_BY_PAGE[page]
            time_on_page = random.randint(low, high)
            ts = session_start + timedelta(seconds=elapsed)
            elapsed += time_on_page

            rows.append({
                "event_id": event_id,
                "session_id": session_id,
                "user_id": user_id,
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "page": _messy_page(page),
                "time_on_page_seconds": str(time_on_page) if random.random() > 0.1 else f" {time_on_page} ",
                "sequence_number": str(seq),
            })
            event_id += 1

        # Duplicate one random event per ~20 sessions
        if s_idx % 20 == 0 and rows:
            dup = rows[-random.randint(1, min(3, len(rows)))].copy()
            rows.append(dup)

    df = pd.DataFrame(rows)

    # Inject missing values and bad rows
    if len(df) > 10:
        df.loc[df.sample(3).index, "page"] = np.nan
        df.loc[df.sample(2).index, "session_id"] = ""
        df.loc[df.sample(2).index, "time_on_page_seconds"] = "N/A"

    # Exact duplicate row
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)

    df.to_csv(output_path, index=False)
    print(f"Sample messy traffic data generated at: {os.path.abspath(output_path)}")
    print(f"Total events: {len(df)} | Sessions: ~{num_sessions}")


if __name__ == "__main__":
    generate_messy_traffic_data()
