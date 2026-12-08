import os
import time
import requests
import pandas as pd
from datetime import date
from dotenv import load_dotenv

load_dotenv()
APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")
BASE_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"

def fetch_adzuna(what, country="gb", pages=3, per_page=50):
    """Download job postings for one search term in one country."""
    all_jobs = []
    for page in range(1, pages + 1):
        response = requests.get(
            BASE_URL.format(country=country, page=page),
            params={
                "app_id": APP_ID,
                "app_key": APP_KEY,
                "results_per_page": per_page,
                "what": what,
                "content-type": "application/json",
            },
            timeout=30,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if not results:          # no more pages
            break
        all_jobs.extend(results)
        time.sleep(2)            # be polite to the server

    df = pd.json_normalize(all_jobs)   # flattens nested fields
    df["scrape_date"] = date.today().isoformat()
    df["source"] = "adzuna"
    df["search_term"] = what
    df["country"] = country
    return df

if __name__ == "__main__":
    if not APP_ID or not APP_KEY:
        raise SystemExit("Keys not found. Check your .env file.")

    terms = ["data analyst", "junior data analyst", "data scientist",
             "data engineer", "business intelligence"]
    countries = ["gb", "us"]

    frames = []
    for country in countries:
        for term in terms:
            print(f"Fetching '{term}' in {country}...")
            frames.append(fetch_adzuna(term, country))

    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates(subset="id")   # same job can match several searches
    df.to_csv("data/raw/adzuna_raw.csv", index=False)
    print(f"Saved {len(df)} unique jobs")