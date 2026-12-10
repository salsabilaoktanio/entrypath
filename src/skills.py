import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"

# skill name -> (regex pattern, ignore_case)
SKILLS = {
    # languages
    "python": (r"\bpython\b", True),
    "sql": (r"\bsql\b|mysql|postgres|pl/sql", True),
    "r": (r"(?<![\w&])R(?![\w&-])", False),          # case-sensitive: a lone capital R
    "java": (r"\bjava\b", True),
    "scala": (r"\bscala\b", True),
    "sas": (r"\bSAS\b", False),
    "matlab": (r"\bmatlab\b", True),
    # BI and spreadsheets
    "power bi": (r"power\s?bi", True),
    "tableau": (r"\btableau\b", True),
    "excel": (r"\bexcel\b", True),
    "looker": (r"\blooker\b", True),
    "qlik": (r"\bqlik", True),
    # big data and cloud
    "spark": (r"\bspark\b|pyspark", True),
    "hadoop": (r"\bhadoop\b", True),
    "kafka": (r"\bkafka\b", True),
    "airflow": (r"\bairflow\b", True),
    "snowflake": (r"\bsnowflake\b", True),
    "databricks": (r"\bdatabricks\b", True),
    "aws": (r"\baws\b|amazon web services|redshift|\bs3\b", True),
    "azure": (r"\bazure\b", True),
    "gcp": (r"\bgcp\b|google cloud|bigquery", True),
    "docker": (r"\bdocker\b", True),
    "git": (r"\bgit\b|github", True),
    # data science
    "machine learning": (r"machine learning|\bml\b", True),
    "deep learning": (r"deep learning|neural network", True),
    "nlp": (r"\bnlp\b|natural language", True),
    "tensorflow": (r"tensorflow", True),
    "pytorch": (r"pytorch", True),
    "scikit-learn": (r"scikit|sklearn", True),
    "pandas": (r"\bpandas\b", True),
    "numpy": (r"\bnumpy\b", True),
    "statistics": (r"statistic|hypothesis test|regression", True),
    "a/b testing": (r"a/b test|ab test|experimentation", True),
    # concepts
    "etl": (r"\betl\b|\belt\b|data pipeline", True),
    "data modeling": (r"data model", True),
    "data visualization": (r"data visuali[sz]ation|dashboard", True),
    "data warehouse": (r"data warehous", True),
    "communication": (r"communicat", True),
}

COMPILED = {
    name: re.compile(pattern, 0 if not ignore_case else re.I)
    for name, (pattern, ignore_case) in SKILLS.items()
}


def main():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT job_id, title_clean, description FROM jobs_features", conn)
    text = df["title_clean"].fillna("") + " " + df["description"].fillna("")

    rows = []
    for job_id, t in zip(df["job_id"], text):
        for skill, rx in COMPILED.items():
            if rx.search(t):
                rows.append((job_id, skill))

    out = pd.DataFrame(rows, columns=["job_id", "skill"])
    out.to_sql("job_skills", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Saved {len(out)} job-skill pairs for {out['job_id'].nunique()} of {len(df)} jobs")


if __name__ == "__main__":
    main()