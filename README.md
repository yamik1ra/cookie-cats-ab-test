# Cookie Cats A/B Test & Mobile Game Monetization Dashboard

## Business Problem
In mobile puzzle game **Cookie Cats**, players encounter progression gates that require waiting or making an in-app purchase to continue. This project evaluates whether moving the first gate from **level 30 (`gate_30`, control)** to **level 40 (`gate_40`, treatment)** improves Day 1 (`retention_1`) and Day 7 (`retention_7`) player retention and early engagement (`sum_gamerounds`), and pairs the experiment with a **Simulated data** hybrid monetization (IAA + IAP) Excel dashboard.

## Dataset
- **Source:** Kaggle — *Mobile Games A/B Testing: Cookie Cats* (`data/raw/cookie_cats.csv`, 90,189 players; excluded from Git via `.gitignore`).
- **Columns:** `userid`, `version` (`gate_30` or `gate_40`), `sum_gamerounds` (rounds played in first 14 days), `retention_1` (D1 return), `retention_7` (D7 return).
- **Simulated Monetization Dataset:** `data/processed/simulated_daily.csv` (**Simulated data**, 90 days, fixed `seed = 42`) generated independently for portfolio KPI modeling (`ARPDAU`, `eCPM`, `Fill Rate`, `ARPPU`). It is **not** linked to `gate_30` or `gate_40`.

## Project Structure
```text
├── README.md
├── requirements.txt
├── data/
│   ├── raw/cookie_cats.csv
│   └── processed/
│       ├── cookie_cats_clean.csv
│       └── simulated_daily.csv        # Simulated data
├── src/
│   ├── 01_check_data.py
│   ├── 02_ab_test.py
│   ├── 03_engagement.py
│   └── 04_simulate_revenue.py
├── outputs/
│   ├── figures/
│   │   ├── retention_ci.png
│   │   ├── bootstrap_d7.png
│   │   └── rounds_distribution.png
│   └── tables/
│       ├── data_quality.csv
│       ├── ab_results.csv
│       └── engagement.csv
├── dashboard/
│   └── monetization_dashboard.xlsx    # Simulated data
└── report/
    └── recommendation.md
```

## How to Run
1. Place `cookie_cats.csv` at `data/raw/cookie_cats.csv`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the pipeline from the project root:
   ```bash
   python src/01_check_data.py
   python src/02_ab_test.py
   python src/03_engagement.py
   python src/04_simulate_revenue.py
   ```

## Key Results
### 1. Data Quality & SRM Check
- **Total users:** 90,189 (`gate_30`: 44,700; `gate_40`: 45,489), 0 missing values, 0 duplicate `userid`s.
- **0-round players:** 3,994 (retained in analysis); **max rounds:** 49,854 (extreme outlier in `gate_30`, evaluated via sensitivity check).
- **Sample Ratio Mismatch (SRM):** Chi-square = 6.9024, `p = 0.0086` (< 0.05), indicating a slight imbalance from a 50/50 split.

### 2. Retention A/B Test (Full Dataset)
| Metric | `gate_30` (Control) | `gate_40` (Treatment) | Diff (`gate_40 - gate_30`) | Two-Proportion z-test `p` | Bootstrap P(`gate_30 > gate_40`) |
|---|---|---|---|---|---|
| **Day 1 Retention** | 44.82% | 44.23% | -0.59 pp | 0.0744 | 96.32% |
| **Day 7 Retention** | 19.02% | 18.20% | -0.82 pp (-4.31% rel.) | 0.0016 | 99.97% |

- Excluding the single extreme outlier (`sum_gamerounds = 49,854`) yields nearly identical results (`retention_7` `p = 0.0016`).
- **Recommendation:** Keep the gate at **level 30 (`gate_30`)** and do not ship `gate_40`.

### 3. Engagement (`sum_gamerounds`)
- Median rounds: **17** (`gate_30`) vs. **16** (`gate_40`), Mann-Whitney U `p = 0.0502`.
- Players reaching `>= 30` rounds: **37.26%** (`gate_30`) vs. **36.52%** (`gate_40`); `>= 40` rounds: **30.35%** vs. **30.40%**.

### 4. Hybrid Monetization Dashboard (**Simulated data**)
- **90-day simulated averages (`seed = 42`):** Avg DAU = 16,329; Total IAA = \$34,510.87; Total IAP = \$121,366.13; Avg ARPDAU = \$0.1058; Blended eCPM = \$6.59; Avg Fill Rate = 85.14%; Avg Daily ARPPU = \$4.52.

## Limitations
- **SRM (`p = 0.0086`):** Slight assignment imbalance warrants auditing the experiment bucketing pipeline before future tests.
- **Engagement interpretation:** `sum_gamerounds` is measured over 14 days and is directly influenced by gate placement; it is not equivalent to the highest level reached, so retention comparisons conditioned on round buckets are descriptive only.
- **No actual revenue data:** The Kaggle dataset lacks ad impressions and IAP logs; all monetization figures in `dashboard/monetization_dashboard.xlsx` are **Simulated data** and cannot be used to compare `gate_30` vs. `gate_40`.
