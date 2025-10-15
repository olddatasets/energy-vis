from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple
import json

import pandas as pd


def _load_oil_annual(oil_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(oil_csv)
    # Expect columns: Date, Price
    # Convert to annual mean price
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])  # drop badly parsed dates
    df["year"] = df["Date"].dt.year
    annual = df.groupby("year")["Price"].mean().reset_index().rename(columns={"Price": "brent_avg_usd"})
    return annual


def _wide_to_long_years(df: pd.DataFrame, row_label_hint: Optional[str] = None) -> Optional[pd.DataFrame]:
    # Detect wide format where columns are years, first column is a label (e.g., World)
    # Keep rows that look like totals/world and melt
    year_cols = [c for c in df.columns if _is_year(c)]
    if len(year_cols) < 3:
        return None
    id_cols = [c for c in df.columns if c not in year_cols]
    long_df = df.melt(id_vars=id_cols, value_vars=year_cols, var_name="year", value_name="value")
    # Normalize year to int, coerce numbers
    long_df["year"] = long_df["year"].astype(str).str.extract(r"(\d{4})").astype(float).astype("Int64")
    # Choose a candidate total row
    # Heuristics: look for a row whose first id column contains 'world' or 'total'
    label_col = id_cols[0] if id_cols else None
    if label_col is None:
        return None
    if row_label_hint:
        mask = long_df[label_col].astype(str).str.lower().str.contains(row_label_hint.lower(), na=False)
    else:
        mask = long_df[label_col].astype(str).str.lower().str.contains(r"\b(world|total|all countries|global)\b", regex=True, na=False)
    candidate = long_df[mask].copy()
    if candidate.empty:
        return None
    # Clean numeric values
    candidate["value"] = (
        candidate["value"].astype(str).str.replace(",", "").str.extract(r"([-+]?\d*\.?\d+)")
    )
    candidate["value"] = pd.to_numeric(candidate["value"], errors="coerce")
    candidate = candidate.dropna(subset=["year", "value"])  # keep numeric years/values
    series = candidate.groupby("year")["value"].sum().reset_index().rename(columns={"value": "energy_value"})
    return series


def _is_year(x) -> bool:
    try:
        s = str(x).strip()
        if len(s) == 4 and s.isdigit():
            y = int(s)
            return 1900 <= y <= 2100
        return False
    except Exception:
        return False


def _detect_energy_series(extracted_dir: Path, table_name: Optional[str] = None, row_label_hint: Optional[str] = None, column_hint: Optional[str] = None) -> Optional[Tuple[Path, pd.DataFrame]]:
    paths = [extracted_dir / table_name] if table_name else sorted(extracted_dir.glob("pdf_table_*.csv"))
    for path in paths:
        try:
            df = pd.read_csv(path)
        except Exception:
            continue
        # If there's a 'year' column, prefer that
        cols = [c.lower() for c in df.columns]
        if "year" in cols:
            ycol = df.columns[cols.index("year")]
            # pick first numeric column other than 'year'
            num_cols = [c for c in df.columns if c != ycol]
            tmp = df[[ycol] + num_cols].copy()
            tmp.columns = ["year"] + num_cols
            # try to coerce numeric columns
            for c in num_cols:
                tmp[c] = pd.to_numeric(tmp[c], errors="coerce")
            # pick a likely global column
            pick = None
            if column_hint:
                # direct match or contains
                for c in num_cols:
                    if column_hint.lower() in str(c).lower():
                        pick = c
                        break
            if pick is None:
                for c in num_cols:
                    lc = c.lower()
                    if any(k in lc for k in ["world", "total", "global", "all countries"]):
                        pick = c
                        break
            if pick is None and num_cols:
                pick = num_cols[0]
            series = tmp[["year", pick]].rename(columns={pick: "energy_value"}).dropna()
            series["year"] = pd.to_numeric(series["year"], errors="coerce")
            series = series.dropna(subset=["year", "energy_value"]).astype({"year": int})
            if len(series) >= 5:
                return path, series

        # Try wide-to-long
        long_series = _wide_to_long_years(df, row_label_hint=row_label_hint)
        if long_series is not None and len(long_series) >= 5:
            return path, long_series
    return None


def combine_oil_with_energy(oil_csv: Path, extracted_dir: Path, out_dir: Path, table_name: Optional[str] = None, row_label_hint: Optional[str] = None, column_hint: Optional[str] = None) -> Optional[Path]:
    if not oil_csv.exists() or not extracted_dir.exists():
        return None
    oil_annual = _load_oil_annual(oil_csv)
    detected = _detect_energy_series(extracted_dir, table_name=table_name, row_label_hint=row_label_hint, column_hint=column_hint)
    if detected is None:
        print("No year-indexed energy series detected in extracted tables.")
        return None
    path, energy_series = detected
    # Merge on year
    combined = pd.merge(oil_annual, energy_series, on="year", how="inner")
    combined = combined.sort_values("year").reset_index(drop=True)
    out_path = out_dir / "combined.csv"
    combined.to_csv(out_path, index=False)
    print(f"Combined using energy table: {path.name}")
    # Write metadata for site/pipeline context
    meta = {
        "energy_table": path.name,
        "table_hint": table_name,
        "row_label_hint": row_label_hint,
        "column_hint": column_hint,
        "records": int(len(combined)),
        "year_min": int(combined["year"].min()) if len(combined) else None,
        "year_max": int(combined["year"].max()) if len(combined) else None,
    }
    (out_dir / "combined.meta.json").write_text(json.dumps(meta, indent=2))
    return out_path
