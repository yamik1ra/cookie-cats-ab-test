"""Step 1: Data quality checks, SRM test, outlier inspection, and clean export."""

from pathlib import Path
import pandas as pd
from scipy.stats import chisquare


def main() -> None:
    raw_path = Path("data/raw/cookie_cats.csv")
    processed_dir = Path("data/processed")
    tables_dir = Path("outputs/tables")
    processed_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(raw_path)

    total_rows = len(df)
    unique_users = df["userid"].nunique()
    duplicate_rows = int(df.duplicated().sum())
    duplicate_userids = int(df["userid"].duplicated().sum())
    missing_values = int(df.isna().sum().sum())

    version_counts = df["version"].value_counts().to_dict()
    n_gate_30 = int(version_counts.get("gate_30", 0))
    n_gate_40 = int(version_counts.get("gate_40", 0))

    # Sample Ratio Mismatch (SRM): Chi-square goodness-of-fit against 50/50 split
    srm_stat, srm_p = chisquare(f_obs=[n_gate_30, n_gate_40], f_exp=[total_rows / 2, total_rows / 2])

    zero_rounds = int((df["sum_gamerounds"] == 0).sum())
    negative_rounds = int((df["sum_gamerounds"] < 0).sum())
    max_rounds = int(df["sum_gamerounds"].max())
    min_rounds = int(df["sum_gamerounds"].min())

    # IQR and extreme outlier thresholds for sum_gamerounds
    q1 = float(df["sum_gamerounds"].quantile(0.25))
    q3 = float(df["sum_gamerounds"].quantile(0.75))
    iqr = q3 - q1
    upper_iqr_fence = q3 + 1.5 * iqr
    iqr_outliers = int((df["sum_gamerounds"] > upper_iqr_fence).sum())
    p99 = float(df["sum_gamerounds"].quantile(0.99))
    extreme_gt_3000 = int((df["sum_gamerounds"] > 3000).sum())

    # Save data quality summary table
    quality_rows = [
        {"metric": "total_rows", "value": total_rows, "notes": "Full raw dataset row count"},
        {"metric": "unique_users", "value": unique_users, "notes": "Distinct userid count"},
        {"metric": "duplicate_rows", "value": duplicate_rows, "notes": "Exact duplicate rows"},
        {"metric": "duplicate_userids", "value": duplicate_userids, "notes": "Duplicate userid count"},
        {"metric": "missing_values_total", "value": missing_values, "notes": "Total NaN across all columns"},
        {"metric": "dtype_userid", "value": str(df["userid"].dtype), "notes": "Column data type"},
        {"metric": "dtype_version", "value": str(df["version"].dtype), "notes": "Column data type"},
        {"metric": "dtype_sum_gamerounds", "value": str(df["sum_gamerounds"].dtype), "notes": "Column data type"},
        {"metric": "dtype_retention_1", "value": str(df["retention_1"].dtype), "notes": "Column data type"},
        {"metric": "dtype_retention_7", "value": str(df["retention_7"].dtype), "notes": "Column data type"},
        {"metric": "n_gate_30", "value": n_gate_30, "notes": f"{n_gate_30 / total_rows:.4%} of total"},
        {"metric": "n_gate_40", "value": n_gate_40, "notes": f"{n_gate_40 / total_rows:.4%} of total"},
        {"metric": "srm_chi2_stat", "value": round(float(srm_stat), 6), "notes": "Chi-square vs 50/50 split"},
        {"metric": "srm_p_value", "value": round(float(srm_p), 6), "notes": "Significant SRM if p < 0.05"},
        {"metric": "zero_gamerounds_users", "value": zero_rounds, "notes": "Retained in clean dataset per rule"},
        {"metric": "negative_gamerounds_users", "value": negative_rounds, "notes": "Invalid negative values"},
        {"metric": "min_gamerounds", "value": min_rounds, "notes": "Minimum sum_gamerounds"},
        {"metric": "max_gamerounds", "value": max_rounds, "notes": "Maximum sum_gamerounds (extreme outlier)"},
        {"metric": "q1_gamerounds", "value": q1, "notes": "25th percentile"},
        {"metric": "median_gamerounds", "value": float(df["sum_gamerounds"].median()), "notes": "50th percentile"},
        {"metric": "q3_gamerounds", "value": q3, "notes": "75th percentile"},
        {"metric": "p99_gamerounds", "value": round(p99, 2), "notes": "99th percentile"},
        {"metric": "iqr_outliers_count", "value": iqr_outliers, "notes": f"sum_gamerounds > {upper_iqr_fence:.1f}"},
        {"metric": "extreme_outliers_gt_3000", "value": extreme_gt_3000, "notes": "sum_gamerounds > 3000"},
    ]
    quality_df = pd.DataFrame(quality_rows)
    quality_df.to_csv(tables_dir / "data_quality.csv", index=False)

    # Keep full dataset in clean export (no 0-round removal; extreme outlier flagged for sensitivity comparison)
    clean_df = df.copy()
    clean_df["is_zero_rounds"] = clean_df["sum_gamerounds"] == 0
    clean_df["is_extreme_outlier"] = clean_df["sum_gamerounds"] > 3000
    clean_df.to_csv(processed_dir / "cookie_cats_clean.csv", index=False)

    print("=== Step 1: Data Quality Summary ===")
    print(quality_df.to_string(index=False))


if __name__ == "__main__":
    main()
