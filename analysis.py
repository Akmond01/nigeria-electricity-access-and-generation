"""Nigeria electricity access and generation mix: analysis and data-quality checks.

Reads two World Bank WDI downloads (Excel) from data/raw/:
  - access_to_electricity.xlsx    (total, rural and urban access, % of population)
  - electricity_production.xlsx   (share of electricity production by source, % of total)

Reshapes them to long format, runs consistency checks, writes tables and charts.

Usage:
    python analysis.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
OUTPUT_DIR = Path("outputs")

ACCESS_FILE = RAW_DIR / "access_to_electricity.xlsx"
PRODUCTION_FILE = RAW_DIR / "electricity_production.xlsx"

ACCESS_SERIES = {
    "EG.ELC.ACCS.ZS": "total",
    "EG.ELC.ACCS.RU.ZS": "rural",
    "EG.ELC.ACCS.UR.ZS": "urban",
}
PRODUCTION_SERIES = {
    "EG.ELC.COAL.ZS": "coal",
    "EG.ELC.HYRO.ZS": "hydro",
    "EG.ELC.NGAS.ZS": "natural_gas",
    "EG.ELC.NUCL.ZS": "nuclear",
    "EG.ELC.PETR.ZS": "oil",
    "EG.ELC.RNWX.ZS": "renewables_excl_hydro",
}

SUM_TOLERANCE = 0.5   # production shares summing above 100 + this are flagged (percentage points)
YOY_THRESHOLD = 5.0   # year-on-year change in access above this is flagged (percentage points)


def load_wdi(path: Path, series_map: dict, n_series: int) -> pd.DataFrame:
    """Read the data block of a WDI Excel download and return a wide year x series table."""
    raw = pd.read_excel(path, sheet_name="Data", nrows=n_series, na_values=[".."])
    year_cols = {c: int(str(c)[:4]) for c in raw.columns if "[YR" in str(c)}
    raw = raw.rename(columns=year_cols)
    raw["series"] = raw["Series Code"].map(series_map)
    if raw["series"].isna().any():
        raise ValueError(f"Unexpected series codes in {path}")
    wide = raw.set_index("series")[sorted(year_cols.values())].apply(pd.to_numeric, errors="coerce").T
    wide.index.name = "year"
    return wide


def data_quality_checks(access: pd.DataFrame, production: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(check, year, value, status, note):
        rows.append({"check": check, "year": year, "value": value, "status": status, "note": note})

    # 1. Completeness
    for name, table in (("access", access), ("production", production)):
        for year, row in table.iterrows():
            missing = row[row.isna()].index.tolist()
            if len(missing) == len(row):
                add(f"{name}: completeness", year, None, "EMPTY", "No series has a value")
            elif missing:
                add(f"{name}: completeness", year, None, "PARTIAL", f"Missing: {', '.join(missing)}")

    # 2. Access: urban >= total >= rural
    for year, row in access.dropna().iterrows():
        ok = row["urban"] >= row["total"] >= row["rural"]
        add("access: urban >= total >= rural", year, None, "OK" if ok else "FAIL", "")

    # 3. Access: implied urban population share should move smoothly
    complete = access.dropna()
    implied = 100 * (complete["total"] - complete["rural"]) / (complete["urban"] - complete["rural"])
    for year, value in implied.items():
        add("access: implied urban share (%)", year, round(value, 2), "INFO",
            "(total - rural) / (urban - rural)")
    steps = implied.diff().dropna()
    add("access: implied urban share step range", None,
        f"{steps.min():.2f} to {steps.max():.2f} points per year",
        "OK" if steps.min() > 0 else "CHECK",
        "Smooth, steady rise suggests the three series are consistent with each other")

    # 4. Access: large year-on-year swings
    for col in ("total", "rural", "urban"):
        delta = complete[col].diff().dropna()
        for year, change in delta.items():
            if abs(change) > YOY_THRESHOLD:
                add(f"access ({col}): year-on-year change", year, round(change, 1), "FLAG",
                    f"Change above {YOY_THRESHOLD} percentage points")

    # 5. Production shares: sum of reported sources
    for year, row in production.iterrows():
        if row.isna().all():
            continue
        total = row.sum(skipna=True)
        if row.isna().any():
            add("production: share sum", year, round(total, 2), "INCOMPLETE",
                f"Sum of available series only; missing: {', '.join(row[row.isna()].index)}")
        elif total > 100 + SUM_TOLERANCE:
            add("production: share sum", year, round(total, 2), "FLAG",
                "Above 100%; the metadata explains sums below 100 (unlisted sources), not above")
        else:
            add("production: share sum", year, round(total, 2), "OK", "Within tolerance")

    return pd.DataFrame(rows)


def plot_access(access: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    labels = {"urban": "Urban", "total": "National", "rural": "Rural"}
    for col in ("urban", "total", "rural"):
        ax.plot(access.index, access[col], marker="o", markersize=3, label=labels[col])
    big = access["rural"].diff().abs() > YOY_THRESHOLD
    ax.scatter(access.index[big], access.loc[big, "rural"], s=70, facecolors="none",
               edgecolors="red", linewidths=1.5, label=f"Rural: change > {YOY_THRESHOLD:g} points in a year")
    ax.set_title("Access to electricity in Nigeria (% of population)")
    ax.set_xlabel("Year")
    ax.set_ylabel("% of population")
    ax.set_ylim(0, 100)
    ax.set_xticks(list(access.index[::2]))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_generation(production: pd.DataFrame, path: Path) -> None:
    complete = production.dropna()
    plot_cols = ["natural_gas", "hydro", "renewables_excl_hydro", "oil"]
    fig, ax = plt.subplots(figsize=(9, 5))
    bottom = pd.Series(0.0, index=complete.index)
    for col in plot_cols:
        ax.bar(complete.index, complete[col], bottom=bottom, label=col.replace("_", " "))
        bottom += complete[col]
    ax.axhline(100, color="black", linestyle="--", linewidth=1)
    ax.text(complete.index.min() - 0.4, 100.5, "100%", fontsize=8)
    ax.set_title("Share of electricity production by source (years with all series reported)")
    ax.set_xlabel("Year")
    ax.set_ylabel("% of total production")
    ax.set_ylim(0, 106)
    ax.set_xticks(list(complete.index))
    ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_share_sum(production: pd.DataFrame, path: Path) -> None:
    complete = production.dropna()
    totals = complete.sum(axis=1)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    colors = ["tab:red" if t > 100 + SUM_TOLERANCE else "tab:blue" for t in totals]
    ax.bar(totals.index, totals, color=colors)
    ax.axhline(100, color="black", linestyle="--", linewidth=1)
    for x, t in totals.items():
        ax.text(x, t + 0.2, f"{t:.1f}", ha="center", fontsize=8)
    ax.set_ylim(95, 105)
    ax.set_xticks(list(totals.index))
    ax.set_title("Sum of reported production shares (should not exceed 100%)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Sum of shares (%)")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    access = load_wdi(ACCESS_FILE, ACCESS_SERIES, n_series=3)
    production = load_wdi(PRODUCTION_FILE, PRODUCTION_SERIES, n_series=6)

    access.round(2).to_csv(PROCESSED_DIR / "access_to_electricity.csv")
    production.round(4).to_csv(PROCESSED_DIR / "electricity_production_shares.csv")

    checks = data_quality_checks(access, production)
    checks.to_csv(OUTPUT_DIR / "data_quality_checks.csv", index=False)

    plot_access(access.dropna(), OUTPUT_DIR / "access_trends.png")
    plot_generation(production, OUTPUT_DIR / "generation_mix.png")
    plot_share_sum(production, OUTPUT_DIR / "production_share_sum.png")

    valid = access.dropna()
    first, last = valid.index.min(), valid.index.max()
    print(f"Access data: {first}-{last}")
    print((valid.loc[[first, last]]).round(1).to_string())
    print(f"Urban-rural gap: {valid.loc[first, 'urban'] - valid.loc[first, 'rural']:.1f} -> "
          f"{valid.loc[last, 'urban'] - valid.loc[last, 'rural']:.1f} points")

    complete = production.dropna()
    print(f"\nProduction shares, complete years: {complete.index.min()}-{complete.index.max()}")
    print(complete.round(2).to_string())

    print("\nFlags and problems:")
    flagged = checks[checks["status"].isin(["FLAG", "FAIL", "INCOMPLETE", "PARTIAL", "EMPTY"])]
    print(flagged.to_string(index=False))
    print(f"\nOutputs written to {OUTPUT_DIR}/ and {PROCESSED_DIR}/")


if __name__ == "__main__":
    main()
