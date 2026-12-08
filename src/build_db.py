import sys
import glob
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent   # the entrypath folder
sys.path.insert(0, str(ROOT))                   # so "from src.schema" works

from src.schema import remotive_to_common, adzuna_to_common, kaggle_to_common

RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "jobs.db"


def load_remotive():
    return remotive_to_common(pd.read_csv(RAW / "remotive_raw.csv"))


def load_adzuna():
    return adzuna_to_common(pd.read_csv(RAW / "adzuna_raw.csv"))


def load_kaggle():
    frames = []
    for path in glob.glob(str(RAW / "kaggle" / "*.csv")):
        d = pd.read_csv(path)
        d["search_term"] = Path(path).stem.replace("_", " ")
        frames.append(d)
    kaggle = pd.concat(frames, ignore_index=True)
    return kaggle_to_common(kaggle)


def main():
    loaders = {
        "remotive": load_remotive,
        "adzuna": load_adzuna,
        "kaggle": load_kaggle,
    }

    parts = []
    for name, loader in loaders.items():
        try:
            df = loader()
            print(f"{name}: {len(df)} rows")
            parts.append(df)
        except FileNotFoundError as e:
            print(f"Skipping {name}: file not found ({e.filename})")

    all_jobs = pd.concat(parts, ignore_index=True)

    conn = sqlite3.connect(DB_PATH)
    all_jobs.to_sql("jobs_raw", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Saved {len(all_jobs)} rows to {DB_PATH.name}")


if __name__ == "__main__":
    main()