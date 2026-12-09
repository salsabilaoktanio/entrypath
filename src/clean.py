import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"


def strip_html(text):
    """Remove HTML tags, keep the readable text."""
    if not isinstance(text, str):
        return text
    return BeautifulSoup(text, "html.parser").get_text(" ", strip=True)


def clean_company(name):
    """Kaggle names look like 'Acme\\n3.8'. Keep only the part before the line break."""
    if not isinstance(name, str):
        return name
    return name.split("\n")[0].strip()


def parse_salary(text):
    """'$56K-$102K (Glassdoor est.)' -> (56000.0, 102000.0). Hourly rates are annualised."""
    if not isinstance(text, str):
        return (np.nan, np.nan)
    found = re.findall(r"\$\s?(\d+(?:\.\d+)?)\s*([kK])?", text)
    if not found:
        return (np.nan, np.nan)
    vals = [float(n) * (1000 if k else 1) for n, k in found[:2]]
    if "hour" in text.lower():
        vals = [v * 2080 for v in vals]      # 40 hours x 52 weeks
    if len(vals) == 1:
        vals = vals * 2
    return (vals[0], vals[1])


def main():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM jobs_raw", conn)
    n_raw = len(df)

    # 1. Tidy text fields
    df["company"] = df["company"].apply(clean_company)
    is_remotive = df["source"] == "remotive"
    df.loc[is_remotive, "description"] = df.loc[is_remotive, "description"].apply(strip_html)
    for col in ["title", "company", "location"]:
        df[col] = df[col].astype("string").str.strip()

    # 2. Remove duplicates
    df = df.drop_duplicates(subset=["title", "company", "location", "description"])
    print(f"Duplicates removed: {n_raw - len(df)} (raw {n_raw} -> {len(df)})")

    # 3. Salary: parse text into numbers where we don't already have numbers
    mask = df["salary_min"].isna() & df["salary_raw"].notna()
    parsed = df.loc[mask, "salary_raw"].apply(parse_salary)
    df.loc[mask, "salary_min"] = parsed.str[0]
    df.loc[mask, "salary_max"] = parsed.str[1]

    # 3b. Salary validation: remove values we can't trust
    df.loc[df["source"] == "remotive", ["salary_min", "salary_max"]] = np.nan  # free text, only 14 rows
    df["salary_min"] = df["salary_min"].replace(0, np.nan)                     # Adzuna uses 0 for "missing"

    valid = (
        df["salary_min"].between(10_000, 400_000)
        & df["salary_max"].between(10_000, 400_000)
        & (df["salary_min"] <= df["salary_max"])
    )
    had_any = df["salary_min"].notna() | df["salary_max"].notna()
    print(f"Invalid salaries removed: {(had_any & ~valid).sum()}")
    df.loc[~valid, ["salary_min", "salary_max"]] = np.nan
    df["salary_mid"] = (df["salary_min"] + df["salary_max"]) / 2

    # 4. Salary currency and where the number came from
    df["salary_currency"] = df["country"].map({"gb": "GBP", "us": "USD"})
    df.loc[mask, "salary_currency"] = df.loc[mask, "salary_currency"].fillna("USD")
    df.loc[df["salary_min"].isna(), "salary_currency"] = np.nan

    raw = df["salary_raw"].fillna("")
    predicted = pd.to_numeric(df["salary_is_predicted"], errors="coerce") == 1
    origin = pd.Series(np.nan, index=df.index, dtype="object")
    has_sal = df["salary_min"].notna()
    origin[has_sal] = "listed"
    origin[has_sal & raw.str.contains("Glassdoor est", case=False)] = "glassdoor_estimate"
    origin[has_sal & predicted] = "predicted"
    df["salary_origin"] = origin

    df.to_sql("jobs_clean", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Saved {len(df)} rows to jobs_clean")


if __name__ == "__main__":
    main()