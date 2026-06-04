# HEDIS Quality Measure Analysis
# Looking at 2025 CMS Medicare Advantage Star Ratings data
# This script reads the CMS files, cleans up the data, and finds which plans are doing bad

import pandas as pd
import numpy as np

# the CMS files use a weird encoding so we need latin-1
ENC = "latin-1"

# file names (make sure these are in the same folder as this script)
MEASURE_FILE = "2025 Star Ratings Data Table - Measure Data (Dec 2 2024).csv"
SUMMARY_FILE = "2025 Star Ratings Data Table - Summary Ratings (Dec 2 2024).csv"

# we only care about the 16 clinical HEDIS measures (C01 through C16)
HEDIS_MEASURES = []
for n in range(1, 17):
    HEDIS_MEASURES.append(f"C{n:02d}")  # makes C01, C02, ..., C16


# step 1: load the big CMS measure file
def load_measure_data():
    # the real column headers are on row 3 (index 2) in the CMS file
    df = pd.read_csv(MEASURE_FILE, header=2, encoding=ENC, dtype=str)

    # first 5 columns are plan info but they import with weird names so rename them
    old_names = df.columns[:5].tolist()
    df = df.rename(columns={
        old_names[0]: "contract_id",
        old_names[1]: "org_type",
        old_names[2]: "contract_name",
        old_names[3]: "marketing_name",
        old_names[4]: "parent_org",
    })

    # keep only real contracts - they look like H1234, S5678, etc.
    df = df[df["contract_id"].str.match(r"^[A-Z]\d", na=False)].copy()

    # grab just the columns we want (plan info + HEDIS measure columns)
    measure_columns = []
    for col in df.columns:
        if str(col)[:3] in HEDIS_MEASURES:
            measure_columns.append(col)

    columns_to_keep = ["contract_id", "contract_name", "parent_org", "org_type"] + measure_columns
    df = df[columns_to_keep]

    # convert from wide format to long format (one row per plan + measure combo)
    df_long = df.melt(
        id_vars=["contract_id", "contract_name", "parent_org", "org_type"],
        value_vars=measure_columns,
        var_name="measure_full",
        value_name="raw_value",
    )

    # pull out just the short code (like C01) and the measure name
    df_long["measure_code"] = df_long["measure_full"].str[:3]
    df_long["measure_name"] = df_long["measure_full"].str.split(":").str[1].str.strip()

    return df_long


# step 2: convert the raw cell value to a number we can work with
def clean_value(v):
    # some cells are empty or say "No data available" or "Plan too small"
    # for those we return NaN (not a number) so we can skip them later
    if pd.isna(v):
        return np.nan

    s = str(v).strip()

    # some values have a % sign at the end, remove it
    if s.endswith("%"):
        s = s[:-1].strip()

    # try converting to a float
    try:
        return float(s)
    except ValueError:
        # couldn't convert it, probably a text placeholder
        return np.nan


# step 3: main function that ties everything together
def main():
    print("Loading data...")
    df_long = load_measure_data()

    # apply our cleaning function to every raw value
    df_long["score"] = df_long["raw_value"].apply(clean_value)

    # --- output 1: save the long format table (good for SQL or drill-downs) ---
    output1 = df_long[[
        "contract_id", "contract_name", "parent_org", "org_type",
        "measure_code", "measure_name", "raw_value", "score",
    ]]
    output1.to_csv("hedis_long.csv", index=False)
    print("Saved hedis_long.csv")

    # --- output 2: build a summary table with one row per plan ---

    # drop rows where score is NaN since we can't average those
    df_scored = df_long.dropna(subset=["score"])

    # group by plan and calculate average score + how many measures they reported
    plan_summary = df_scored.groupby(
        ["contract_id", "contract_name", "parent_org", "org_type"]
    ).agg(
        avg_hedis_score=("score", "mean"),
        measures_reported=("score", "count")
    ).reset_index()

    # only keep plans that reported at least 5 measures (otherwise not meaningful)
    plan_summary = plan_summary[plan_summary["measures_reported"] >= 5].copy()

    # round the average score to 1 decimal place
    plan_summary["avg_hedis_score"] = plan_summary["avg_hedis_score"].round(1)

    # flag plans in the bottom 25% as underperforming
    bottom_25_cutoff = plan_summary["avg_hedis_score"].quantile(0.25)
    plan_summary["performance_flag"] = np.where(
        plan_summary["avg_hedis_score"] <= bottom_25_cutoff,
        "Underperforming",
        "OK"
    )

    # rank all plans (1 = best)
    plan_summary["national_rank"] = plan_summary["avg_hedis_score"].rank(
        ascending=False, method="min"
    ).astype(int)

    # sort by score so worst ones show up first
    plan_summary = plan_summary.sort_values("avg_hedis_score")

    plan_summary.to_csv("hedis_plan_summary.csv", index=False)
    print("Saved hedis_plan_summary.csv")

    # --- print some quick stats to the console ---
    total_plans = plan_summary["contract_id"].nunique()
    num_underperforming = (plan_summary["performance_flag"] == "Underperforming").sum()

    print()
    print(f"Total plans analyzed: {total_plans}")
    print(f"Bottom 25% cutoff score: {bottom_25_cutoff:.1f}%")
    print(f"Underperforming plans: {num_underperforming}")

    # show the 5 worst performing measures nationally
    print()
    print("5 weakest HEDIS measures (lowest national average):")
    worst_measures = (
        df_scored.groupby("measure_name")["score"]
        .mean()
        .round(1)
        .sort_values()
        .head(5)
    )
    print(worst_measures.to_string())

    # show the 10 lowest scoring plans
    print()
    print("10 lowest scoring plans:")
    bottom_10 = plan_summary[["contract_id", "contract_name", "avg_hedis_score", "measures_reported"]].head(10)
    print(bottom_10.to_string(index=False))


# only run main() if we're running this file directly (not importing it)
if __name__ == "__main__":
    main()
