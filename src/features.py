import re
import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"

# Rules are checked in this order, and the first match wins.
ROLE_RULES = [
    ("data_engineer", r"data engineer|\betl\b|big data|data architect|analytics engineer|data platform|database engineer|data warehouse|data model|data integration|data pipeline"),
    ("data_scientist", r"data scien|machine learning|\bml\b|\bai\b|applied scientist|research scientist|decision scientist|computer scientist|bioinformatics|statistician|deep learning|\bnlp\b|computer vision|quantitative (?:researcher|analyst)"),
    ("bi_analyst", r"business intelligence|\bbi\b|reporting analyst|power bi|tableau|insights? analyst|data visuali[sz]ation"),
    ("business_analyst", r"business (?:\w+ )?analyst|systems? analyst|business operations"),
    ("data_analyst", r"\bdata\b|analytics"),
]
GENERAL_ANALYST = r"analyst"

# If a title is junk, fall back to the role we searched for
SEARCH_TERM_ROLE = {
    "businessanalyst": "business_analyst",
    "dataanalyst": "data_analyst",
    "juniordataanalyst": "data_analyst",
    "dataengineer": "data_engineer",
    "datascientist": "data_scientist",
    "businessintelligence": "bi_analyst",
}

JUNK_TITLES = {"", "nan", "analyst", "scientist", "engineer", "location", "job description",
               "responsibilities", "position type", "job summary"}


def clean_title(title):
    """'Job Description\\nScrum Master\\nFocus on...' -> 'Scrum Master'. Drops (Remote) style brackets."""
    if not isinstance(title, str):
        return title
    title = title.encode("ascii", "ignore").decode()   # drop garbled characters like â
    t = re.sub(r"^\s*job description\s*", "", title, flags=re.I)
    t = t.strip().split("\n")[0]                       # first line only
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", t)        # remove (...) and [...]
    t = re.sub(r"\s+", " ", t).strip(" -|,:")
    return t[:100]


def role_from_search_term(search_term):
    """'BusinessAnalyst raw' and 'business analyst' both become 'businessanalyst'."""
    s = re.sub(r"[^a-z]", "", str(search_term).lower().replace("raw", ""))
    return SEARCH_TERM_ROLE.get(s, "other")


def is_junk_title(t):
    """Titles that tell us nothing: description text, or one vague word."""
    t = str(t).lower().strip()
    return len(t) >= 80 or t in JUNK_TITLES or t.startswith("job summary")

def assign_role(title, search_term=""):
    t = str(title).lower()
    if "data entry" in t:
        return "other"
    if is_junk_title(t):
        return role_from_search_term(search_term)
    for role, pattern in ROLE_RULES:
        if re.search(pattern, t):
            return role
    if re.search(GENERAL_ANALYST, t):
        return "general_analyst"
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

def min_years_experience(text):
    """'3+ years of experience' -> 3. '0-2 years experience' -> 0. No mention -> NaN."""
    if not isinstance(text, str):
        return np.nan
    pattern = r"(\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs?)\b"
    for m in re.finditer(pattern, text, flags=re.I):
        window = text[max(0, m.start() - 60): m.end() + 80].lower()
        if "experience" in window and int(m.group(1)) <= 15:
            return int(m.group(1))
    return np.nan

def main():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM jobs_clean", conn)

    df["title_clean"] = df["title"].apply(clean_title)
    df["role_group"] = [assign_role(t, s) for t, s in zip(df["title_clean"], df["search_term"])]
    df["seniority"] = df["title_clean"].apply(assign_seniority)
    df["is_data_role"] = ~df["role_group"].isin(["other", "general_analyst"])
    df["min_years_exp"] = df["description"].apply(min_years_experience)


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