# Nigeria Electricity Access and Generation Mix: Analysis and Data-Quality Checks

An analysis of Nigeria's access to electricity (2005–2023) and the sources of its electricity production (2015–2022), built from two World Bank World Development Indicators downloads. The repo also runs consistency checks on the data and reports what the sources do and do not support.

## Key findings

- **National access rose from 46.8% (2005) to 61.2% (2023).** Urban access was 83.8% in 2005 and 85.0% in 2023, so the gain came mainly from rural areas (23.1% to 32.9%). The urban–rural gap narrowed from 60.7 to 52.1 percentage points but is still above 50.
- **Natural gas dominates generation:** 75–86% of electricity production in every year with data (85.7% in 2015, 79.5% in 2021). Hydro supplies most of the rest (14.3% in 2015, 20.3% in 2021, 24.3% in 2022).
- **Renewables other than hydro are small but growing:** from 0.08% in 2015 to 3.51% in 2021 in this dataset. Treat the 2021 figure with caution (see below).

![Access to electricity](outputs/access_trends.png)

Write-up: TODO – paste your LinkedIn post URL

## Data-quality findings

The checks are in `analysis.py` and the full log is in `outputs/data_quality_checks.csv`.

1. **Production shares add up to more than 100% in 2020 and 2021 (100.64% and 103.30%).** The metadata says shares may sum to less than 100% because geothermal, solar and wind are not shown, but that cannot explain a sum above 100%. The jump comes from the non-hydro renewables series (0.79% in 2020, 3.51% in 2021) while gas and hydro stayed about the same, which points to a revision or classification change in one series. I have not been able to confirm the cause from these files.
2. **Gaps:** electricity production is empty for 2023 and 2024, and in 2022 coal, nuclear, oil and non-hydro renewables are missing, so 2022 cannot be compared with earlier years. Access data is empty for 2024.
3. **Rural access moves too much from year to year for a slow-changing quantity.** It swings by more than 5 points in six years (up 7.5 in 2011, up 8.1 in 2016, down 11.4 in 2017, up 8.4 in 2018, down 5.5 in 2019, up 5.9 in 2023). National access shows two such swings (2011, 2016) and urban access three (2011, 2018, 2021). The source methodology describes household surveys as the basis, so survey differences may explain some of this; I have not tested that.
4. **The three access series are consistent with each other.** Urban access is always above national, and national above rural. Solving national = urban share × urban access + (1 − urban share) × rural access for the urban population share gives a smooth rise from 39.0% (2005) to 54.3% (2023), about 0.8 points a year. This suggests the noise is in the access estimates themselves, not in a mismatch between the series.

For analysis, I would use multi-year trends (for example 2005–2010 versus 2018–2023) instead of single-year changes in rural access, and I would not use 2020–2022 generation shares without checking the source.

![Production share check](outputs/production_share_sum.png)

## Data

| File                                   | Indicator codes                                                              | Source                                                                                  |
| -------------------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `data/raw/access_to_electricity.xlsx`  | `EG.ELC.ACCS.ZS`, `.RU.ZS`, `.UR.ZS`                                         | World Bank SDG 7.1.1 Electrification Dataset (Global Electrification Database), via WDI |
| `data/raw/electricity_production.xlsx` | `EG.ELC.COAL.ZS`, `.HYRO.ZS`, `.NGAS.ZS`, `.NUCL.ZS`, `.PETR.ZS`, `.RNWX.ZS` | IEA Energy Statistics, via WDI                                                          |

Both are from World Development Indicators, last updated 10 July 2025, and are licensed CC BY-4.0 (attribution required). Raw downloads are included unchanged.

## Method

1. Read the data block of each WDI Excel file and reshape it to one row per year, with one column per series.
2. Run completeness checks (empty and partial years).
3. Check that urban ≥ national ≥ rural access, and calculate the urban population share implied by the three series.
4. Flag year-on-year changes in access above 5 percentage points (an arbitrary screening threshold, set in `analysis.py`).
5. Sum the production shares by year and flag sums above 100% (tolerance 0.5 points).
6. Write tidy tables and charts.

## How to run

```bash
git clone https://github.com/<your-username>/nigeria-electricity-access-and-generation.git
cd nigeria-electricity-access-and-generation
pip install -r requirements.txt
python analysis.py
```

Outputs: `outputs/data_quality_checks.csv`, `outputs/access_trends.png`, `outputs/generation_mix.png`, `outputs/production_share_sum.png`, and tidy tables in `data/processed/`.

## Repository structure

```
.
├── README.md
├── LICENSE
├── requirements.txt
├── analysis.py
├── data/
│   ├── raw/
│   └── processed/
└── outputs/
```

## Limitations

- Shares are of production, not of installed capacity or consumption, and say nothing about reliability or supply hours.
- Generation data covers only 2015–2022 and is complete for 2015–2021.
- "Access" is a household-survey measure and does not capture the quality or reliability of supply, or off-grid and self-generation.
- The flags show where the data needs checking; they do not show which value is wrong.

## Author

Monday Akor – energy data analyst, Replenish Energy Limited, Nigeria
LinkedIn: www.linkedin.com/in/monday-akor-a9a98615a

## Licence

Code is released under the MIT Licence (see `LICENSE`). The data is CC BY-4.0, attributed above.
