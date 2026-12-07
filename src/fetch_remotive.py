import requests
import pandas as pd
from datetime import date

URL = "https://remotive.com/api/remote-jobs"

def fetch_remotive(category="data"):
    """Download job postings from Remotive and return a DataFrame."""
    # sends a request to the API
    response = requests.get(
        URL,
        params={"category": category},
        headers={"User-Agent": "EntryPath-student-project"},
        timeout=30,
    )
    # makes the code fail if sth went wrong 
    response.raise_for_status()      # stops with an error if the request failed
    jobs = response.json()["jobs"]   # converts the response into the list of jobs inside the JSON
    df = pd.DataFrame(jobs) # turns the list into a table
    df["scrape_date"] = date.today().isoformat() #add scrape date and source columns which will matter later for analysis
    df["source"] = "remotive"
    return df

if __name__ == "__main__":
    df = fetch_remotive()
    df.to_csv("data/raw/remotive_raw.csv", index=False)
    print(f"Saved {len(df)} jobs")