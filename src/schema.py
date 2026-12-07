COMMON_COLUMNS = [
    "job_id", "title", "company", "location", "job_type",
    "salary_raw", "date_posted", "description", "url",
    "source", "scrape_date",
]

def to_common_schema(df_raw):
    """Convert a raw Remotive DataFrame to the common schema."""
    out = df_raw.rename(columns={
        "id": "job_id",
        "company_name": "company",
        "candidate_required_location": "location",
        "salary": "salary_raw",
        "publication_date": "date_posted",
    })
    return out[COMMON_COLUMNS]