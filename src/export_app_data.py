import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"
OUT = ROOT / "app" / "data"

KEEP = [
    "job_id", "title_clean", "company", "location", "country", "source",
    "role_group", "seniority", "is_remote", "min_years_exp",
    "salary_min", "salary_max", "salary_mid", "salary_currency", "salary_origin",
    "url", "industry", "sector",
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    jobs = pd.read_sql("SELECT * FROM jobs_features WHERE is_data_role = 1", conn)
    jobs = jobs[[c for c in KEEP if c in jobs.columns]]

    skills = pd.read_sql("SELECT * FROM job_skills", conn)
    skills = skills[skills["job_id"].isin(jobs["job_id"])]
    conn.close()

    jobs.to_csv(OUT / "jobs.csv", index=False)
    skills.to_csv(OUT / "job_skills.csv", index=False)

    for name in ["jobs.csv", "job_skills.csv"]:
        size = (OUT / name).stat().st_size / 1e6
        print(f"{name}: {size:.1f} MB")
    print(f"{len(jobs)} jobs, {len(skills)} job-skill pairs")


if __name__ == "__main__":
    main()