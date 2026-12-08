import numpy as np
COMMON_COLUMNS = [
    "job_id", "title", "company", "location", "country", "job_type",
    "category", "salary_raw", "salary_min", "salary_max",
    "salary_is_predicted", "date_posted", "description", "url",
    "source", "search_term", "scrape_date",
    "industry", "sector", "company_size",
]

def _finish(df):
    # keep only the common columns; any column a source lacks is filled with empty values
    return df.reindex(columns=COMMON_COLUMNS)

def remotive_to_common(df_raw):
    out = df_raw.rename(columns={
        "id": "job_id",
        "company_name": "company",
        "candidate_required_location": "location",
        "salary": "salary_raw",
        "publication_date": "date_posted",
    })
    return _finish(out)

def adzuna_to_common(df_raw):
    out = df_raw.rename(columns={
        "id": "job_id",
        "company.display_name": "company",
        "location.display_name": "location",
        "category.label": "category",
        "contract_time": "job_type",
        "created": "date_posted",
        "redirect_url": "url",
    })
    return _finish(out)

def kaggle_to_common(df_raw):
    out = df_raw.replace({-1: np.nan, "-1": np.nan})   # Kaggle's "missing" marker
    out = out.rename(columns={
        "Job Title": "title",
        "Company Name": "company",
        "Location": "location",
        "Salary Estimate": "salary_raw",
        "Job Description": "description",
        "Industry": "industry",
        "Sector": "sector",
        "Size": "company_size",
    })
    out["job_id"] = "kaggle_" + out.index.astype(str)
    out["source"] = "kaggle"
    out["country"] = "us"          # assumption: check that locations are US states
    return _finish(out)