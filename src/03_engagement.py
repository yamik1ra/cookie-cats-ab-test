"""Step 3: Player engagement analysis (game rounds distribution, thresholds, Mann-Whitney U)."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import mannwhitneyu


def compute_engagement(df: pd.DataFrame, dataset_label: str) -> list[dict]:
    g30 = df[df["version"] == "gate_30"]["sum_gamerounds"]
    g40 = df[df["version"] == "gate_40"]["sum_gamerounds"]

    u_stat, u_pval = mannwhitneyu(g30, g40, alternative="two-sided")

    rows = []
    for version_name, series in [("gate_30", g30), ("gate_40", g40)]:
        rows.append(
            {
                "dataset": dataset_label,
                "version": version_name,
                "n_users": len(series),
                "mean_rounds": round(float(series.mean()), 4),
                "std_rounds": round(float(series.std()), 4),
                "median_rounds": float(series.median()),
                "q1_rounds": float(series.quantile(0.25)),
                "q3_rounds": float(series.quantile(0.75)),
                "p90_rounds": float(series.quantile(0.90)),
                "p99_rounds": float(series.quantile(0.99)),
                "max_rounds": int(series.max()),
                "pct_zero_rounds": round(float((series == 0).mean() * 100), 4),
                "pct_ge_30_rounds": round(float((series >= 30).mean() * 100), 4),
                "pct_ge_40_rounds": round(float((series >= 40).mean() * 100), 4),
                "mann_whitney_u": round(float(u_stat), 2),
                "mann_whitney_p_value": round(float(u_pval), 6),
            }
        )
    return rows


def plot_rounds_distribution(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150)

    g30 = df[df["version"] == "gate_30"]["sum_gamerounds"]
    g40 = df[df["version"] == "gate_40"]["sum_gamerounds"]

    # Panel 1: Histogram for 0-100 game rounds (where majority of players sit)
    bins = np.arange(0, 102, 2)
    axes[0].hist(g30[g30 <= 100], bins=bins, alpha=0.55, density=True, color="#2563eb", label="gate_30 (Control)")
    axes[0].hist(g40[g40 <= 100], bins=bins, alpha=0.55, density=True, color="#f97316", label="gate_40 (Treatment)")
    axes[0].axvline(30, color="#1e3a8a", linestyle="--", linewidth=1.2, label="30 rounds")
    axes[0].axvline(40, color="#9a3412", linestyle=":", linewidth=1.2, label="40 rounds")
    axes[0].set_title("Game Rounds Distribution (0 to 100 Rounds)")
    axes[0].set_xlabel("Sum of Game Rounds (14 days)")
    axes[0].set_ylabel("Density")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    # Panel 2: Threshold reach rates (>=30 and >=40 rounds)
    thresholds = ["0 Rounds", ">= 30 Rounds", ">= 40 Rounds"]
    g30_rates = [
        float((g30 == 0).mean() * 100),
        float((g30 >= 30).mean() * 100),
        float((g30 >= 40).mean() * 100),
    ]
    g40_rates = [
        float((g40 == 0).mean() * 100),
        float((g40 >= 30).mean() * 100),
        float((g40 >= 40).mean() * 100),
    ]

    x = np.arange(len(thresholds))
    width = 0.35
    b1 = axes[1].bar(x - width / 2, g30_rates, width, color="#2563eb", alpha=0.88, label="gate_30 (Control)")
    b2 = axes[1].bar(x + width / 2, g40_rates, width, color="#f97316", alpha=0.88, label="gate_40 (Treatment)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(thresholds)
    axes[1].set_ylabel("Share of Players (%)")
    axes[1].set_title("Player Share by Game Rounds Threshold")
    axes[1].set_ylim(0, max(g30_rates + g40_rates) * 1.2)
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)

    for bars in [b1, b2]:
        for bar in bars:
            h = bar.get_height()
            axes[1].text(
                bar.get_x() + bar.get_width() / 2,
                h + 0.6,
                f"{h:.2f}%",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    fig.suptitle("Cookie Cats Engagement: Game Rounds by Gate Version", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    clean_path = Path("data/processed/cookie_cats_clean.csv")
    tables_dir = Path("outputs/tables")
    figures_dir = Path("outputs/figures")
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(clean_path)

    full_rows = compute_engagement(df, "full")
    no_outlier_df = df[~df["is_extreme_outlier"]].copy()
    no_outlier_rows = compute_engagement(no_outlier_df, "excl_extreme_outlier")

    eng_df = pd.DataFrame(full_rows + no_outlier_rows)
    eng_df.to_csv(tables_dir / "engagement.csv", index=False)

    plot_rounds_distribution(df, figures_dir / "rounds_distribution.png")

    print("=== Step 3: Engagement Summary ===")
    cols = [
        "dataset",
        "version",
        "n_users",
        "mean_rounds",
        "median_rounds",
        "pct_zero_rounds",
        "pct_ge_30_rounds",
        "pct_ge_40_rounds",
        "mann_whitney_p_value",
    ]
    print(eng_df[cols].to_string(index=False))


if __name__ == "__main__":
    main()
