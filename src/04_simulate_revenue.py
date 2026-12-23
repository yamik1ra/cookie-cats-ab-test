"""Step 5: Generate simulated daily monetization data and build Excel dashboard."""

from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference

SEED = 42
N_DAYS = 90
START_DATE = "2026-10-01"


def simulate_daily_data() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(start=START_DATE, periods=N_DAYS, freq="D")

    rows = []
    for i, dt in enumerate(dates):
        is_weekend = dt.dayofweek >= 5
        weekend_mult = 1.12 if is_weekend else 1.0
        trend_mult = 1.0 + 0.0012 * i

        dau = int(np.round(15000 * weekend_mult * trend_mult * rng.normal(1.0, 0.04)))
        req_per_dau = float(np.clip(rng.normal(4.2, 0.18), 3.4, 5.2))
        ad_requests = int(np.round(dau * req_per_dau))

        fill_rate = float(np.clip(rng.normal(0.85, 0.02), 0.76, 0.93))
        ad_impressions = int(np.round(ad_requests * fill_rate))

        ecpm = float(np.clip(rng.normal(6.50, 0.35) * (1.04 if is_weekend else 1.0), 4.8, 8.5))
        ad_revenue = round(ad_impressions / 1000.0 * ecpm, 2)

        payer_conv = float(np.clip(rng.normal(0.018, 0.0015) * (1.06 if is_weekend else 1.0), 0.011, 0.026))
        payers = int(np.round(dau * payer_conv))

        arppu_target = float(np.clip(rng.normal(4.50, 0.35), 3.2, 6.2))
        iap_revenue = round(payers * arppu_target, 2)

        rows.append(
            {
                "date": dt.strftime("%Y-%m-%d"),
                "dau": dau,
                "ad_requests": ad_requests,
                "ad_impressions": ad_impressions,
                "ad_revenue": ad_revenue,
                "iap_revenue": iap_revenue,
                "payers": payers,
            }
        )

    return pd.DataFrame(rows)


def build_excel_dashboard(df: pd.DataFrame, out_path: Path) -> None:
    wb = Workbook()

    # Colors & Styles
    navy_fill = PatternFill("solid", fgColor="1E3A8A")
    sub_fill = PatternFill("solid", fgColor="DBEAFE")
    warn_fill = PatternFill("solid", fgColor="FEF3C7")
    card_fill = PatternFill("solid", fgColor="F8FAFC")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=16, bold=True, color="1E3A8A")
    warn_font = Font(name="Calibri", size=11, bold=True, color="92400E")
    bold_font = Font(name="Calibri", size=11, bold=True, color="0F172A")
    kpi_val_font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
    thin_side = Side(style="thin", color="CBD5E1")
    box_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # ------------------------------------------------------------------
    # Sheet 1: Dashboard
    # ------------------------------------------------------------------
    ws_dash = wb.active
    ws_dash.title = "Dashboard"
    ws_dash.views.sheetView[0].showGridLines = True

    ws_dash["A1"] = "Mobile Game Hybrid Monetization Dashboard (IAA + IAP)"
    ws_dash["A1"].font = title_font
    ws_dash.merge_cells("A1:H1")

    ws_dash["A2"] = "Simulated data — Synthetic 90-day benchmark dataset (Seed = 42). Do NOT use to infer gate_30 vs gate_40 impact."
    ws_dash["A2"].font = warn_font
    ws_dash["A2"].fill = warn_fill
    ws_dash["A2"].alignment = Alignment(horizontal="left", vertical="center")
    ws_dash.merge_cells("A2:H2")
    ws_dash.row_dimensions[2].height = 24

    last_row = len(df) + 1  # Daily_Data starts at row 2

    kpis = [
        ("A4", "Avg DAU", f"=AVERAGE(Daily_Data!B2:B{last_row})", "#,##0"),
        ("C4", "Total Revenue ($)", f"=SUM(Daily_Data!H2:H{last_row})", "$#,##0.00"),
        ("E4", "Avg ARPDAU ($)", f"=AVERAGE(Daily_Data!I2:I{last_row})", "$0.000"),
        ("G4", "Blended eCPM ($)", f"=SUM(Daily_Data!E2:E{last_row})/SUM(Daily_Data!D2:D{last_row})*1000", "$0.00"),
        ("A7", "Avg Fill Rate", f"=SUM(Daily_Data!D2:D{last_row})/SUM(Daily_Data!C2:C{last_row})", "0.00%"),
        ("C7", "Avg Daily ARPPU ($)", f"=SUM(Daily_Data!F2:F{last_row})/SUM(Daily_Data!G2:G{last_row})", "$0.00"),
        ("E7", "IAA Revenue Share", f"=SUM(Daily_Data!E2:E{last_row})/SUM(Daily_Data!H2:H{last_row})", "0.0%"),
        ("G7", "IAP Revenue Share", f"=SUM(Daily_Data!F2:F{last_row})/SUM(Daily_Data!H2:H{last_row})", "0.0%"),
    ]

    for cell_ref, label, formula, num_fmt in kpis:
        col_idx = ws_dash[cell_ref].column
        row_idx = ws_dash[cell_ref].row
        end_col = get_column_letter(col_idx + 1)

        ws_dash.merge_cells(f"{cell_ref}:{end_col}{row_idx}")
        ws_dash.merge_cells(f"{get_column_letter(col_idx)}{row_idx + 1}:{end_col}{row_idx + 1}")

        lbl_cell = ws_dash[cell_ref]
        lbl_cell.value = label
        lbl_cell.font = bold_font
        lbl_cell.fill = sub_fill
        lbl_cell.alignment = Alignment(horizontal="center", vertical="center")

        val_cell = ws_dash.cell(row=row_idx + 1, column=col_idx, value=formula)
        val_cell.font = kpi_val_font
        val_cell.fill = card_fill
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="center", vertical="center")

        for r in (row_idx, row_idx + 1):
            for c in (col_idx, col_idx + 1):
                ws_dash.cell(row=r, column=c).border = box_border

    for col_letter in ["A", "B", "C", "D", "E", "F", "G", "H"]:
        ws_dash.column_dimensions[col_letter].width = 16

    # ------------------------------------------------------------------
    # Sheet 2: Daily_Data
    # ------------------------------------------------------------------
    ws_data = wb.create_sheet("Daily_Data")
    headers = [
        "date",
        "dau",
        "ad_requests",
        "ad_impressions",
        "ad_revenue",
        "iap_revenue",
        "payers",
        "total_revenue",
        "arpdau",
        "ecpm",
        "fill_rate",
        "arppu_daily",
    ]
    ws_data.append(headers)

    for col_idx in range(1, len(headers) + 1):
        cell = ws_data.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = navy_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r_idx, row in enumerate(df.itertuples(index=False), start=2):
        ws_data.append([
            row.date,
            int(row.dau),
            int(row.ad_requests),
            int(row.ad_impressions),
            float(row.ad_revenue),
            float(row.iap_revenue),
            int(row.payers),
            f"=(E{r_idx}+F{r_idx})",
            f"=(E{r_idx}+F{r_idx})/B{r_idx}",
            f"=E{r_idx}/D{r_idx}*1000",
            f"=D{r_idx}/C{r_idx}",
            f"=F{r_idx}/G{r_idx}",
        ])

        ws_data.cell(row=r_idx, column=2).number_format = "#,##0"
        ws_data.cell(row=r_idx, column=3).number_format = "#,##0"
        ws_data.cell(row=r_idx, column=4).number_format = "#,##0"
        ws_data.cell(row=r_idx, column=5).number_format = "$#,##0.00"
        ws_data.cell(row=r_idx, column=6).number_format = "$#,##0.00"
        ws_data.cell(row=r_idx, column=7).number_format = "#,##0"
        ws_data.cell(row=r_idx, column=8).number_format = "$#,##0.00"
        ws_data.cell(row=r_idx, column=9).number_format = "$0.000"
        ws_data.cell(row=r_idx, column=10).number_format = "$0.00"
        ws_data.cell(row=r_idx, column=11).number_format = "0.00%"
        ws_data.cell(row=r_idx, column=12).number_format = "$0.00"

    for col_idx in range(1, len(headers) + 1):
        ws_data.column_dimensions[get_column_letter(col_idx)].width = 15

    # Charts on Dashboard referencing Daily_Data
    rev_chart = BarChart()
    rev_chart.type = "col"
    rev_chart.grouping = "stacked"
    rev_chart.overlap = 100
    rev_chart.title = "Daily Revenue Breakdown: IAA vs IAP (Simulated data)"
    rev_chart.y_axis.title = "Revenue ($)"
    rev_chart.x_axis.title = "Date"
    rev_data = Reference(ws_data, min_col=5, max_col=6, min_row=1, max_row=last_row)
    rev_cats = Reference(ws_data, min_col=1, min_row=2, max_row=last_row)
    rev_chart.add_data(rev_data, titles_from_data=True)
    rev_chart.set_categories(rev_cats)
    rev_chart.width = 18
    rev_chart.height = 10
    ws_dash.add_chart(rev_chart, "A10")

    arpdau_chart = LineChart()
    arpdau_chart.title = "Daily ARPDAU Trend (Simulated data)"
    arpdau_chart.y_axis.title = "ARPDAU ($)"
    arpdau_chart.x_axis.title = "Date"
    arpdau_data = Reference(ws_data, min_col=9, max_col=9, min_row=1, max_row=last_row)
    arpdau_chart.add_data(arpdau_data, titles_from_data=True)
    arpdau_chart.set_categories(rev_cats)
    arpdau_chart.width = 18
    arpdau_chart.height = 10
    ws_dash.add_chart(arpdau_chart, "E10")

    # ------------------------------------------------------------------
    # Sheet 3: Assumptions
    # ------------------------------------------------------------------
    ws_assump = wb.create_sheet("Assumptions")
    ws_assump.append(["Parameter / Metric", "Value / Formula", "Notes"])
    for col_idx in range(1, 4):
        c = ws_assump.cell(row=1, column=col_idx)
        c.font = header_font
        c.fill = navy_fill

    assump_rows = [
        ["Data Status", "Simulated data", "Synthetic benchmark; independent of Cookie Cats A/B test"],
        ["Random Seed", SEED, "Fixed NumPy default_rng seed for reproducibility"],
        ["Date Range", f"{START_DATE} ({N_DAYS} days)", "Daily granularity with +12% weekend traffic lift"],
        ["Base DAU", 15000, "Slight upward trend (+0.12%/day) with ~4% daily noise"],
        ["Ad Requests / DAU", 4.2, "Normal(4.2, 0.18), clipped [3.4, 5.2]"],
        ["Fill Rate", "85% mean", "ad_impressions / ad_requests (assumes returned ads are shown)"],
        ["Blended eCPM ($)", "$6.50 mean", "ad_revenue / ad_impressions * 1000 (+4% on weekends)"],
        ["Payer Conversion Rate", "1.80% mean", "Daily payers / DAU (+6% on weekends)"],
        ["Daily ARPPU ($)", "$4.50 mean", "iap_revenue / payers"],
        ["ARPDAU Formula", "(ad_revenue + iap_revenue) / dau", "Implemented as dynamic Excel formula in Daily_Data"],
    ]
    for r in assump_rows:
        ws_assump.append(r)

    ws_assump.column_dimensions["A"].width = 24
    ws_assump.column_dimensions["B"].width = 34
    ws_assump.column_dimensions["C"].width = 56

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


def main() -> None:
    df = simulate_daily_data()
    csv_path = Path("data/processed/simulated_daily.csv")
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False)

    xlsx_path = Path("dashboard/monetization_dashboard.xlsx")
    build_excel_dashboard(df, xlsx_path)

    total_ad = df["ad_revenue"].sum()
    total_iap = df["iap_revenue"].sum()
    avg_dau = df["dau"].mean()
    avg_arpdau = ((df["ad_revenue"] + df["iap_revenue"]) / df["dau"]).mean()
    blended_ecpm = total_ad / df["ad_impressions"].sum() * 1000
    avg_fill = df["ad_impressions"].sum() / df["ad_requests"].sum()
    avg_arppu = total_iap / df["payers"].sum()

    print("=== Step 5: Simulated Monetization Summary (Simulated data) ===")
    print(f"Days: {len(df)} | Avg DAU: {avg_dau:,.0f}")
    print(f"Total Ad Revenue (IAA): ${total_ad:,.2f} | Total IAP Revenue: ${total_iap:,.2f}")
    print(f"Avg ARPDAU: ${avg_arpdau:.4f} | Blended eCPM: ${blended_ecpm:.2f}")
    print(f"Avg Fill Rate: {avg_fill:.2%} | Avg Daily ARPPU: ${avg_arppu:.2f}")


if __name__ == "__main__":
    main()
