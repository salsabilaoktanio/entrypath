import math
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

INDIGO, BLUE, LAVENDER, CYAN = "#373B80", "#5276E8", "#E6E7FA", "#55C5D1"

DATA = Path(__file__).parent / "data"
st.set_page_config(page_title="EntryPath", page_icon="🧭", layout="wide")


@st.cache_data
def load():
    return pd.read_csv(DATA / "jobs.csv"), pd.read_csv(DATA / "job_skills.csv")


jobs, skills = load()
skills = skills[skills["skill"] != "communication"]   # keep soft skills out of technical rankings


def hbar(df, x, y, color=BLUE, xtitle=None):
    """Horizontal bar chart sorted from largest to smallest."""
    return (
        alt.Chart(df)
        .mark_bar(color=color)
        .encode(
            x=alt.X(f"{x}:Q", title=xtitle),
            y=alt.Y(f"{y}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=300)),
            tooltip=[y, x],
        )
    )


@st.cache_data
def skill_premium(role, min_n=60):
    """Median estimated salary with a skill vs without it, inside one role (Kaggle)."""
    j = jobs[(jobs["source"] == "kaggle") & (jobs["role_group"] == role) & jobs["salary_mid"].notna()]
    sk = skills[skills["job_id"].isin(j["job_id"])]
    rows = []
    for s, ids in sk.groupby("skill")["job_id"]:
        has = j["job_id"].isin(set(ids))
        if has.sum() >= min_n and (~has).sum() >= min_n:
            w = j.loc[has, "salary_mid"].median()
            wo = j.loc[~has, "salary_mid"].median()
            rows.append((s, int(has.sum()), (w / wo - 1) * 100))
    return pd.DataFrame(rows, columns=["skill", "n", "premium_pct"]).sort_values("premium_pct")


# My rough estimates of study hours to reach a "can use it in a junior job" level.
# These are NOT from the data.
HOURS = {
    "sql": 30, "python": 50, "excel": 20, "statistics": 40, "tableau": 25, "power bi": 25,
    "data visualization": 15, "machine learning": 60, "etl": 30, "r": 40, "spark": 40,
    "aws": 30, "azure": 30, "gcp": 30, "data modeling": 20, "data warehouse": 20,
    "java": 60, "hadoop": 25, "scala": 40, "sas": 30, "git": 8, "airflow": 20,
    "kafka": 20, "docker": 15, "deep learning": 50, "nlp": 40, "a/b testing": 15,
    "pandas": 20, "numpy": 10, "scikit-learn": 25, "tensorflow": 30, "pytorch": 30,
    "snowflake": 15, "databricks": 15, "looker": 15, "qlik": 15, "matlab": 25,
}
DEFAULT_HOURS = 25

PRACTICE = {
    "sql": "Answer 10 business questions on a public dataset using joins and window functions",
    "python": "Clean and analyse a messy CSV in a notebook with pandas",
    "excel": "Build a pivot-table dashboard from a sales dataset",
    "statistics": "Run and explain an A/B test or a regression on real data",
    "tableau": "Publish a one-page dashboard on Tableau Public",
    "power bi": "Build a 2-page report and share screenshots on GitHub",
    "data visualization": "Redesign a bad chart and explain your choices",
    "machine learning": "Predict customer churn and explain the top drivers",
    "etl": "Build a small script that pulls an API, cleans it and loads it into SQLite",
    "spark": "Process a large CSV with PySpark and compare with pandas",
    "aws": "Store a dataset in S3 and query it with Athena",
}

roles_all = sorted(jobs["role_group"].unique())

st.title("EntryPath: data job market explorer")
st.caption("A job-market guide for fresh graduates targeting data roles.")

tab0, tab1, tab2 = st.tabs(["Key findings", "Market explorer", "Skill-gap planner"])

# =============================== TAB 0: KEY FINDINGS ===========================
with tab0:
    kg = jobs[jobs["source"] == "kaggle"].copy()
    ks = skills[skills["job_id"].isin(kg["job_id"])]
    n_k = len(kg)
    n_title = int(kg["seniority"].isin(["entry", "intern"]).sum())
    n_years = int((kg["min_years_exp"] <= 2).sum())

    st.markdown(
        f"Findings from **{n_k:,} data-role postings** (Glassdoor snapshot, ~2020), "
        "after cleaning, de-duplicating and labelling roles and skills."
    )
    m1, m2, m3 = st.columns(3)
    m1.metric("Postings analysed", f"{n_k:,}")
    m2.metric("Say junior or intern in the title", f"{n_title:,}")
    m3.metric("Ask for 0-2 years of experience", f"{n_years:,}")

    # ---- Finding 1: top skills ----
    st.subheader("1. SQL and Python lead the market")
    top = (ks["skill"].value_counts().head(12) / n_k * 100).round(1)
    top_df = top.reset_index()
    top_df.columns = ["skill", "pct"]
    st.altair_chart(hbar(top_df, "pct", "skill", BLUE, "% of postings mentioning the skill"))
    st.caption(
        f"**{top.index[0]}** appears in {top.iloc[0]:.0f}% of postings, **{top.index[1]}** in "
        f"{top.iloc[1]:.0f}% and **{top.index[2]}** in {top.iloc[2]:.0f}%. "
        "Soft skills such as communication are left out of this ranking."
    )

    # ---- Finding 2: each role has a signature ----
    st.subheader("2. Every role has its own skill signature")
    role_n = kg["role_group"].value_counts()
    top12 = list(top.index)
    m = ks[ks["skill"].isin(top12)].merge(kg[["job_id", "role_group"]], on="job_id")
    pivot = (m.groupby(["skill", "role_group"]).size().unstack(fill_value=0) / role_n * 100).round(0)
    hm = pivot.reindex(top12).reset_index().melt(id_vars="skill", var_name="role", value_name="pct")
    base = alt.Chart(hm).encode(
        x=alt.X("role:N", title=None, axis=alt.Axis(labelAngle=-20)),
        y=alt.Y("skill:N", sort=top12, title=None),
    )
    rect = base.mark_rect().encode(
        color=alt.Color("pct:Q", scale=alt.Scale(range=[LAVENDER, INDIGO]), legend=None),
        tooltip=["skill", "role", "pct"],
    )
    labels = base.mark_text().encode(
        text=alt.Text("pct:Q", format=".0f"),
        color=alt.condition(alt.datum.pct > 45, alt.value("white"), alt.value(INDIGO)),
    )
    st.altair_chart(rect + labels)
    st.caption(
        "Each cell is the % of that role's postings asking for the skill. Compare the columns: "
        "BI analysts lean on visualization tools, engineers on ETL and cloud, scientists on "
        "machine learning and statistics. Sample sizes: "
        + ", ".join(f"{r} {n:,}" for r, n in role_n.items())
        + ". Smaller groups give noisier percentages."
    )

    # ---- Finding 3: skill stacks ----
    st.subheader("3. Which skills travel together")
    sets = ks.groupby("job_id")["skill"].agg(set).reindex(kg["job_id"])
    sets = sets.apply(lambda s: s if isinstance(s, set) else set())

    def share(*req):
        return sets.apply(lambda s: set(req) <= s).mean() * 100

    stacks = pd.DataFrame({
        "stack": ["Python + SQL", "Python + SQL + Tableau", "Python + SQL + Power BI",
                  "Python + Spark", "Python + SQL + Spark"],
        "pct": [share("python", "sql"), share("python", "sql", "tableau"),
                share("python", "sql", "power bi"), share("python", "spark"),
                share("python", "sql", "spark")],
    }).round(1)
    st.altair_chart(hbar(stacks, "pct", "stack", INDIGO, "% of postings asking for the whole stack"))
    st.caption(
        f"Tableau appears in {share('tableau'):.0f}% of postings and Power BI in {share('power bi'):.0f}%, "
        "so in this ~2020 snapshot Tableau was the more requested visualization tool."
    )

    # ---- Finding 4: entry level ----
    st.subheader("4. Entry-level jobs hide behind ordinary titles")
    hidden = pd.DataFrame({
        "how a fresh grad would find them": ["Junior/intern in the title", "Ask for 0-2 years"],
        "postings": [n_title, n_years],
    })
    st.altair_chart(hbar(hidden, "postings", "how a fresh grad would find them", CYAN, "Postings"))
    st.caption(
        f"Searching by title finds only {n_title:,} postings, but {n_years:,} ask for two years of "
        "experience or less. Search by requirements, not only by the word 'junior'. "
        "(The second number only counts postings that state a number of years.)"
    )

    kg["level"] = kg["seniority"].map({"entry": "entry", "intern": "entry",
                                       "senior": "senior", "manager": "senior"})
    lvl_n = kg["level"].value_counts()
    top8 = list(top.index[:8])
    ls = ks[ks["skill"].isin(top8)].merge(kg[["job_id", "level"]], on="job_id")
    ls = ls[ls["level"].notna()]
    lp = (ls.groupby(["skill", "level"]).size().unstack(fill_value=0) / lvl_n * 100).round(1)
    lp = lp.reindex(top8).reset_index().melt(id_vars="skill", var_name="level", value_name="pct")
    lvl_chart = (
        alt.Chart(lp)
        .mark_bar()
        .encode(
            x=alt.X("skill:N", sort=top8, title=None, axis=alt.Axis(labelAngle=-25)),
            xOffset="level:N",
            y=alt.Y("pct:Q", title="% of postings"),
            color=alt.Color("level:N", title="Title level",
                            scale=alt.Scale(domain=["entry", "senior"], range=[CYAN, INDIGO])),
            tooltip=["skill", "level", "pct"],
        )
    )
    st.altair_chart(lvl_chart)
    st.caption(
        f"Entry-level titles (n={lvl_n.get('entry', 0):,}) vs senior and manager titles "
        f"(n={lvl_n.get('senior', 0):,}). SQL and statistics are asked for at every level, Excel is "
        "asked for more at entry level, and Python, machine learning and Spark are asked for far "
        "more as seniority rises. Part of this gap is role mix, since entry titles skew towards "
        "business analyst roles."
    )

    # ---- Finding 5: salary ----
    st.subheader("5. Salary: the role matters more than any single skill")
    sal = kg[kg["salary_mid"].notna()].groupby("role_group")["salary_mid"].agg(["count", "median"]).reset_index()
    sal.columns = ["role", "n", "median"]
    st.altair_chart(hbar(sal, "median", "role", INDIGO, "Median estimated salary (USD)"))
    st.caption(
        "Glassdoor **estimates**, not employer-stated pay. "
        "Sample sizes: " + ", ".join(f"{r} {n:,}" for r, n in zip(sal["role"], sal["n"])) + "."
    )

    prem_role = st.selectbox(
        "Skill salary premium inside one role",
        roles_all,
        index=roles_all.index("data_analyst") if "data_analyst" in roles_all else 0,
    )
    prem = skill_premium(prem_role)
    if prem.empty:
        st.info("Not enough postings with salary data for this role.")
    else:
        prem["direction"] = prem["premium_pct"].apply(lambda v: "higher" if v >= 0 else "lower")
        pchart = (
            alt.Chart(prem)
            .mark_bar()
            .encode(
                x=alt.X("premium_pct:Q", title="% difference in median estimated salary: with skill vs without"),
                y=alt.Y("skill:N", sort="-x", title=None),
                color=alt.Color("direction:N", legend=None,
                                scale=alt.Scale(domain=["higher", "lower"], range=[BLUE, CYAN])),
                tooltip=["skill", "n", "premium_pct"],
            )
        )
        st.altair_chart(pchart)
        best = prem.iloc[-1]
        st.caption(
            f"Within {prem_role}, the largest difference is for **{best['skill']}** "
            f"(+{best['premium_pct']:.0f}%, {int(best['n'])} postings). Comparing inside one role matters: "
            "across all roles, Python looks like a +33% skill mostly because data scientists earn more. "
            "These are estimates tied to title, company and location, so treat them as hints."
        )

    # ---- Limits ----
    st.subheader("What these findings can and can't tell you")
    st.info(
        "- The skill findings come from a **~2020 Glassdoor snapshot**, not from today's market.\n"
        "- Most salaries are **estimates**. Employer-listed salaries are far fewer.\n"
        "- **Current Adzuna postings** have truncated text, so they can't confirm which skills are rising or falling.\n"
        "- Skills are found by **keyword matching**, which can miss synonyms or catch false matches.\n"
        "- Job postings are **not hires**. They show what employers ask for, not what they pay or accept."
    )

# =============================== TAB 1: EXPLORER ===============================
with tab1:
    f1, f2, f3 = st.columns(3)
    source_label = f1.radio(
        "Dataset",
        ["Glassdoor snapshot (Kaggle, ~2020)", "Current postings (Adzuna)"],
    )
    source = "kaggle" if source_label.startswith("Glassdoor") else "adzuna"
    chosen_roles = f2.multiselect("Role", roles_all, default=roles_all)
    levels = ["entry", "intern", "unspecified", "senior", "manager"]
    chosen_levels = f3.multiselect("Seniority (from title)", levels, default=levels)

    if source == "adzuna":
        st.warning(
            "Adzuna descriptions are short snippets, so skill percentages are under-reported. "
            "Use the Glassdoor snapshot for skill rankings."
        )

    view = jobs[
        (jobs["source"] == source)
        & jobs["role_group"].isin(chosen_roles)
        & jobs["seniority"].isin(chosen_levels)
    ]

    c1, c2, c3 = st.columns(3)
    c1.metric("Postings", f"{len(view):,}")
    c2.metric("With min. years stated",
              f"{view['min_years_exp'].notna().mean() * 100:.0f}%" if len(view) else "n/a")
    c3.metric("Remote", f"{view['is_remote'].mean() * 100:.0f}%" if len(view) else "n/a")

    st.subheader("Most requested skills")
    if len(view) == 0:
        st.info("No postings match these filters.")
    else:
        s = skills[skills["job_id"].isin(view["job_id"])]
        top_e = (s["skill"].value_counts().head(15) / len(view) * 100).round(1)
        chart_df = top_e.reset_index()
        chart_df.columns = ["skill", "pct"]
        st.altair_chart(hbar(chart_df, "pct", "skill", BLUE, "% of selected postings"))

# =============================== TAB 2: PLANNER ================================
with tab2:
    st.subheader("Which skills should I learn first?")
    left, right = st.columns([1, 2])

    with left:
        role = st.selectbox("Target role", roles_all,
                            index=roles_all.index("data_analyst") if "data_analyst" in roles_all else 0)
        have = st.multiselect("Skills you already have", sorted(skills["skill"].unique()))
        hours_pw = st.slider("Study hours per week", 3, 30, 10)

    # Skill demand comes from the Kaggle snapshot (full-length descriptions)
    role_jobs = jobs[(jobs["source"] == "kaggle") & (jobs["role_group"] == role)]
    entry_friendly = role_jobs[
        (role_jobs["min_years_exp"] <= 2) | role_jobs["seniority"].isin(["entry", "intern"])
    ]
    if len(entry_friendly) >= 50:
        target, basis = entry_friendly, "entry-friendly postings (asking 0-2 years, or a junior/intern title)"
    else:
        target, basis = role_jobs, "all postings for this role (too few entry-level ones to use alone)"

    ts = skills[skills["job_id"].isin(target["job_id"])]
    demand = (ts.groupby("skill").size() / max(len(target), 1) * 100).sort_values(ascending=False)

    per_job = ts.groupby("job_id")["skill"].agg(list)
    per_job = per_job[per_job.str.len() >= 2]      # need at least 2 detected skills to judge a match

    def ready_share(skill_set):
        """% of postings where you hold at least 70% of the skills they list."""
        if len(per_job) == 0:
            return 0.0
        scores = per_job.apply(lambda sk: sum(x in skill_set for x in sk) / len(sk))
        return float((scores >= 0.7).mean() * 100)

    gap = demand[(~demand.index.isin(have)) & (demand >= 5)]

    with right:
        if len(target) == 0 or gap.empty:
            st.info("Nothing to recommend with these choices: you may already cover the common skills.")
        else:
            st.caption(f"Based on {len(target):,} {basis}. Skill data: Glassdoor snapshot (~2020).")

            plan, week = [], 1
            for skill, pct in gap.head(6).items():
                h = HOURS.get(skill, DEFAULT_HOURS)
                w = max(1, math.ceil(h / hours_pw))
                plan.append({
                    "Weeks": f"{week}" if w == 1 else f"{week}-{week + w - 1}",
                    "Skill": skill,
                    "Asked in": f"{pct:.0f}% of postings",
                    "Est. hours": h,
                    "Practice project": PRACTICE.get(skill, "Use it in one portfolio project"),
                })
                week += w
            plan_df = pd.DataFrame(plan)

            now = ready_share(set(have))
            after = ready_share(set(have) | set(plan_df["Skill"]))
            p1, p2, p3 = st.columns(3)
            p1.metric("Postings you're ready for now", f"{now:.0f}%")
            p2.metric("After this plan", f"{after:.0f}%", f"+{after - now:.0f} pts")
            p3.metric("Plan length", f"{week - 1} weeks")

            st.markdown("**Skills you're missing, ranked by demand**")
            gap_df = gap.head(10).round(1).reset_index()
            gap_df.columns = ["skill", "pct"]
            st.altair_chart(hbar(gap_df, "pct", "skill", CYAN, "% of target postings"))

            st.markdown("**Your week-by-week plan**")
            st.dataframe(plan_df, hide_index=True)
            st.caption("Hours are rough estimates to reach junior-job level, not data. "
                       "'Ready' means you hold at least 70% of a posting's detected skills.")
            st.download_button("Download plan (CSV)", plan_df.to_csv(index=False),
                               file_name="entrypath_plan.csv")

    # Current openings (Adzuna): filtered by role and level only, because snippets are too short for skills
    st.markdown("---")
    st.markdown("**Current openings for this role (Adzuna)**")
    live = jobs[
        (jobs["source"] == "adzuna") & (jobs["role_group"] == role)
        & jobs["seniority"].isin(["entry", "intern", "unspecified"])
        & ((jobs["min_years_exp"] <= 2) | jobs["min_years_exp"].isna())
    ]
    if live.empty:
        st.info("No current openings match.")
    else:
        st.dataframe(
            live[["title_clean", "company", "location", "country", "url"]].head(25),
            hide_index=True,
            column_config={"url": st.column_config.LinkColumn("Apply", display_text="Open")},
        )
        st.caption(f"Showing up to 25 of {len(live)} postings that don't ask for more than 2 years. "
                   "Skill matching isn't possible here because Adzuna text is truncated.")