import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"

# Rules are checked in this order, and the first match wins.
ROLE_RULES = [
    ("data_engineer", r"data engineer|\betl\b|big data|data architect|analytics engineer|data platform|database engineer|data warehouse"),
    ("data_scientist", r"data scien|machine learning|\bml\b|\bai\b|applied scientist|research scientist|statistician|deep learning|\bnlp\b|computer vision"),
    ("bi_analyst", r"business intelligence|\bbi\b|reporting analyst|power bi|tableau|insights? analyst"),
    ("business_analyst", r"business analyst|systems analyst"),
    ("data_analyst", r"data analy|analytics|data associate|data specialist"),
]


def clean_title(title):
    """'Job Description\\nScrum Master\\nFocus on...' -> 'Scrum Master'. Drops (Remote) style brackets."""
    if not isinstance(title, str):
        return title
    t = re.sub(r"^\s*job description\s*", "", title, flags=re.I)
    t = t.strip().split("\n")[0]                       # first line only
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", t)        # remove (...) and [...]
    t = re.sub(r"\s+", " ", t).strip(" -|,:")
    return t[:100]


def assign_role(title):
    t = str(title).lower()
    if "data entry" in t:
        return "other"
    for role, pattern in ROLE_RULES:
        if re.search(pattern, t):
            return role
    return "other"


def assign_seniority(title):
    t = str(title).lower()
    if re.search(r"\b(intern|internship|trainee|apprentice|placement)\b", t):
        return "intern"
    if re.search(r"\b(director|head of|vp|vice president|chief|manager)\b", t):
        return "manager"
    if re.search(r"\b(senior|sr|lead|principal|staff)\b", t):
        return "senior"
    if re.search(r"\b(junior|jr|entry[- ]level|entry|graduate|grad|associate)\b", t):
        return "entry"
    return "unspecified"


def main():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM jobs_clean", conn)

    df["title_clean"] = df["title"].apply(clean_title)
    df["role_group"] = df["title_clean"].apply(assign_role)
    df["seniority"] = df["title_clean"].apply(assign_seniority)
    df["is_data_role"] = df["role_group"] != "other"

    # Remote flag: Remotive is remote-only; otherwise look for the word in title/location
    text = (df["title"].fillna("") + " " + df["location"].fillna("")).str.lower()
    df["is_remote"] = (df["source"] == "remotive") | text.str.contains("remote")

    df.to_sql("jobs_features", conn, if_exists="replace", index=False)
    conn.close()

    print(f"Saved {len(df)} rows to jobs_features")
    print("\nRole groups:\n", df["role_group"].value_counts().to_string())
    print("\nSeniority:\n", df["seniority"].value_counts().to_string())


if __name__ == "__main__":
    main()