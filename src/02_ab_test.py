"""Step 2: Retention A/B test (two-proportion z-test, 95% CI, and bootstrap)."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from statsmodels.stats.proportion import proportions_ztest, proportion_confint, confint_proportions_2indep

SEED = 42
N_BOOT = 10000


def analyze_retention(df: pd.DataFrame, dataset_label: str, rng: np.random.Generator) -> tuple[list[dict], np.ndarray]:
    g30 = df[df["version"] == "gate_30"]
    g40 = df[df["version"] == "gate_40"]

    rows = []
    boot_d7_diffs = np.empty(0)

    for metric in ["retention_1", "retention_7"]:
        n30 = len(g30)
        n40 = len(g40)
        k30 = int(g30[metric].sum())
        k40 = int(g40[metric].sum())
        p30 = k30 / n30
        p40 = k40 / n40
        diff_40_minus_30 = p40 - p30
        rel_lift_pct = (p40 - p30) / p30 * 100.0

        # Two-sided two-proportion z-test
        z_stat, p_val = proportions_ztest([k30, k40], [n30, n40], alternative="two-sided")

        # 95% Wilson CIs for each group
        ci30_low, ci30_high = proportion_confint(k30, n30, alpha=0.05, method="wilson")
        ci40_low, ci40_high = proportion_confint(k40, n40, alpha=0.05, method="wilson")

        # 95% Newcombe CI for difference (gate_40 - gate_30)
        diff_ci_low, diff_ci_high = confint_proportions_2indep(
            k40, n40, k30, n30, method="newcomb", compare="diff", alpha=0.05
        )

        # Bootstrap resampling for difference (gate_40 - gate_30)
        arr30 = g30[metric].to_numpy(dtype=np.float64)
        arr40 = g40[metric].to_numpy(dtype=np.float64)
        boot_diffs = np.empty(N_BOOT, dtype=np.float64)
        for i in range(N_BOOT):
            s30 = rng.choice(arr30, size=n30, replace=True).mean()
            s40 = rng.choice(arr40, size=n40, replace=True).mean()
            boot_diffs[i] = s40 - s30

        boot_mean = float(boot_diffs.mean())
        boot_ci_low, boot_ci_high = np.percentile(boot_diffs, [2.5, 97.5])
        prob_g30_gt_g40 = float((boot_diffs < 0).mean())

        if metric == "retention_7" and dataset_label == "full":
            boot_d7_diffs = boot_diffs

        rows.append(
            {
                "dataset": dataset_label,
                "metric": metric,
                "n_gate_30": n30,
                "n_gate_40": n40,
                "retained_gate_30": k30,
                "retained_gate_40": k40,
                "rate_gate_30": round(p30, 6),
                "ci95_low_gate_30": round(float(ci30_low), 6),
                "ci95_high_gate_30": round(float(ci30_high), 6),
                "rate_gate_40": round(p40, 6),
                "ci95_low_gate_40": round(float(ci40_low), 6),
                "ci95_high_gate_40": round(float(ci40_high), 6),
                "diff_gate40_minus_gate30": round(diff_40_minus_30, 6),
                "diff_ci95_low": round(float(diff_ci_low), 6),
                "diff_ci95_high": round(float(diff_ci_high), 6),
                "relative_lift_pct": round(rel_lift_pct, 4),
                "z_stat": round(float(z_stat), 6),
                "p_value": round(float(p_val), 6),
                "boot_mean_diff": round(boot_mean, 6),
                "boot_ci95_low": round(float(boot_ci_low), 6),
                "boot_ci95_high": round(float(boot_ci_high), 6),
                "boot_prob_gate30_gt_gate40": round(prob_g30_gt_g40, 4),
            }
        )

    return rows, boot_d7_diffs


def plot_retention_ci(full_rows: list[dict], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), dpi=150)
    titles = {"retention_1": "Day 1 Retention (95% CI)", "retention_7": "Day 7 Retention (95% CI)"}
    colors = ["#2563eb", "#f97316"]

    for ax, row in zip(axes, full_rows):
        rates = [row["rate_gate_30"] * 100, row["rate_gate_40"] * 100]
        err_low = [
            (row["rate_gate_30"] - row["ci95_low_gate_30"]) * 100,
            (row["rate_gate_40"] - row["ci95_low_gate_40"]) * 100,
        ]
        err_high = [
            (row["ci95_high_gate_30"] - row["rate_gate_30"]) * 100,
            (row["ci95_high_gate_40"] - row["rate_gate_40"]) * 100,
        ]

        x = np.arange(2)
        bars = ax.bar(x, rates, width=0.5, color=colors, alpha=0.88, yerr=[err_low, err_high], capsize=6)
        ax.set_xticks(x)
        ax.set_xticklabels(["gate_30 (Control)", "gate_40 (Treatment)"])
        ax.set_ylabel("Retention Rate (%)")
        ax.set_title(f"{titles[row['metric']]}\np-value = {row['p_value']:.4f}")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_ylim(0, max(rates) * 1.22)

        for bar, rate in zip(bars, rates):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                rate + max(err_high) + 0.6,
                f"{rate:.2f}%",
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="bold",
            )

    fig.suptitle("Cookie Cats A/B Test: Retention Rates by Gate Version (n = 90,189)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_bootstrap_d7(boot_d7_diffs: np.ndarray, out_path: Path) -> None:
    diffs_pp = boot_d7_diffs * 100.0  # percentage points (gate_40 - gate_30)
    ci_low, ci_high = np.percentile(diffs_pp, [2.5, 97.5])
    mean_diff = float(diffs_pp.mean())
    prob_neg = float((diffs_pp < 0).mean()) * 100.0

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.hist(diffs_pp, bins=60, color="#3b82f6", alpha=0.75, edgecolor="white", linewidth=0.5, density=True)
    ax.axvline(0.0, color="#dc2626", linestyle="--", linewidth=1.8, label="Zero Difference (0.00 pp)")
    ax.axvline(mean_diff, color="#1e3a8a", linestyle="-", linewidth=1.8, label=f"Mean Diff: {mean_diff:.2f} pp")
    ax.axvline(ci_low, color="#475569", linestyle=":", linewidth=1.5, label=f"95% CI: [{ci_low:.2f}, {ci_high:.2f}] pp")
    ax.axvline(ci_high, color="#475569", linestyle=":", linewidth=1.5)

    ax.set_title(
        f"Bootstrap Distribution of Day 7 Retention Difference (gate_40 - gate_30)\n"
        f"{N_BOOT:,} Resamples | P(gate_30 > gate_40) = {prob_neg:.2f}%",
        fontsize=11,
        fontweight="bold",
    )
    ax.set_xlabel("Day 7 Retention Difference (percentage points)")
    ax.set_ylabel("Density")
    ax.legend(loc="upper left", frameon=True)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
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
    rng = np.random.default_rng(SEED)

    full_rows, boot_d7_diffs = analyze_retention(df, "full", rng)
    no_outlier_df = df[~df["is_extreme_outlier"]].copy()
    no_outlier_rows, _ = analyze_retention(no_outlier_df, "excl_extreme_outlier", rng)

    results_df = pd.DataFrame(full_rows + no_outlier_rows)
    results_df.to_csv(tables_dir / "ab_results.csv", index=False)

    plot_retention_ci(full_rows, figures_dir / "retention_ci.png")
    plot_bootstrap_d7(boot_d7_diffs, figures_dir / "bootstrap_d7.png")

    print("=== Step 2: A/B Test Retention Results ===")
    cols = [
        "dataset",
        "metric",
        "rate_gate_30",
        "rate_gate_40",
        "diff_gate40_minus_gate30",
        "p_value",
        "boot_ci95_low",
        "boot_ci95_high",
        "boot_prob_gate30_gt_gate40",
    ]
    print(results_df[cols].to_string(index=False))


if __name__ == "__main__":
    main()
