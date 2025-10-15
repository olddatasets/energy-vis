Combine the energy data of https://github.com/datasets/oil-prices and the local PDF which contains oil data.

Quickstart

- Install dependencies: `pip install -r requirements.txt`
- Run the pipeline end-to-end:
  - `python scripts/pipeline.py download-oil`
  - `python scripts/pipeline.py extract-pdf "Statistical Review of World Energy.pdf"`
  - `python scripts/pipeline.py summarize-tables`
  - `python scripts/pipeline.py combine`
  - `python scripts/pipeline.py plot --scatter --normalize zscore`
  - `python scripts/pipeline.py analyze`

What this does

- Downloads Brent crude oil daily prices and stores them under `data/raw/oil/brent-daily.csv`.
- Extracts all detectable tables from the provided PDF into `data/extracted/`, one CSV per table.
- Summarizes extracted tables to help locate year-based energy series.
- Combines annual-average Brent price with a detected year-indexed energy table into `data/processed/combined.csv`.
  - You can target a specific table/metric:
    - `python scripts/pipeline.py combine --table pdf_table_p25_0.csv --row-label "world"`
    - For long tables with a `year` column: `python scripts/pipeline.py combine --table pdf_table_pXX_Y.csv --column "world"`
  - Or use defaults from `config/defaults.json`:
    - `python scripts/pipeline.py combine --use-defaults`

Notes

- PDF table extraction varies by document layout. The pipeline uses `pdfplumber` which is lightweight and robust for many structured tables. If a table is missed, try tweaking `--pages` or adjust the detector in `scripts/pdf_utils.py`.
- The `combine` step looks for a table containing a `year` column and at least one numeric column that looks like a "world" or "total" series. If none is found, the script will tell you which tables look close.

Repo layout

- `scripts/` — pipeline, downloaders, extractors, helpers
- `data/raw/` — original files (downloaded)
- `data/extracted/` — CSVs extracted from the PDF tables
- `data/processed/` — cleaned/combined CSVs ready for analysis
  - `combined.csv` — merged annual series
  - `stats.csv` — correlation and OLS stats
- `data/figures/` — generated figures
  - `combined.png` — dual-axis time series
  - `scatter_regression.png` — scatter with regression line

Plot options

- `--normalize {none|zscore|minmax}` to show both series on a comparable scale.
