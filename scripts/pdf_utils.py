from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd
import pdfplumber


@dataclass
class ExtractedTable:
    page: int
    index: int
    path: Path
    df: pd.DataFrame


def extract_pdf_tables(pdf_path: Path, out_dir: Path, pages: str = "all") -> List[ExtractedTable]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tables: List[ExtractedTable] = []
    with pdfplumber.open(pdf_path) as pdf:
        page_iter: Iterable[pdfplumber.page.Page]
        if pages == "all":
            page_iter = pdf.pages
        else:
            # pdfplumber supports page numbers starting at 1
            selected = []
            for part in pages.split(","):
                part = part.strip()
                if not part:
                    continue
                if "-" in part:
                    a, b = part.split("-", 1)
                    selected.extend(range(int(a), int(b) + 1))
                else:
                    selected.append(int(part))
            page_iter = (pdf.pages[i - 1] for i in selected if 1 <= i <= len(pdf.pages))

        for p_idx, page in enumerate(page_iter, start=1):
            extracted = page.extract_tables()
            for t_idx, table in enumerate(extracted):
                if not table or len(table) == 0:
                    continue
                df = pd.DataFrame(table)
                # Heuristics: promote first non-empty row to header if looks like header
                header_row = _detect_header_row(df)
                if header_row is not None:
                    df.columns = df.iloc[header_row].astype(str).str.strip()
                    df = df.iloc[header_row + 1 :].reset_index(drop=True)
                df = _clean_df(df)
                out_path = out_dir / f"pdf_table_p{page.page_number}_{t_idx}.csv"
                df.to_csv(out_path, index=False)
                tables.append(ExtractedTable(page=page.page_number, index=t_idx, path=out_path, df=df))
    return tables


def _detect_header_row(df: pd.DataFrame) -> Optional[int]:
    # If first row contains many non-null strings, treat as header
    for i in range(min(3, len(df))):
        row = df.iloc[i]
        non_null = row.notna().sum()
        if non_null >= max(2, int(0.5 * len(row))):
            return i
    return None


def _clean_df(df: pd.DataFrame) -> pd.DataFrame:
    # Strip whitespace and drop completely empty columns/rows
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    # Clean each column by position to handle duplicate names
    for i in range(df.shape[1]):
        s = df.iloc[:, i].astype(str)
        s = s.str.strip().replace({"None": None, "nan": None})
        df.iloc[:, i] = s
    df = df.replace(r"\s+", " ", regex=True)
    # Drop columns that are all NaN/empty strings
    df = df.dropna(axis=1, how="all")
    df = df.loc[:, (df != "").any(axis=0)]
    # Drop rows that are all NaN/empty strings
    df = df.replace("", pd.NA)
    df = df.dropna(axis=0, how="all")
    df = df.reset_index(drop=True)
    return df


def summarize_extracted_tables(extracted_dir: Path) -> None:
    paths = sorted(extracted_dir.glob("pdf_table_*.csv"))
    if not paths:
        print("No extracted tables found in", extracted_dir)
        return
    print(f"Found {len(paths)} tables. Summaries:")
    for p in paths:
        try:
            df = pd.read_csv(p)
        except Exception as e:
            print(f"- {p.name}: failed to read CSV ({e})")
            continue
        cols = list(df.columns)
        nrows, ncols = df.shape
        year_cols = [c for c in cols if _looks_like_year_col(df, c)]
        has_year_column = any(c.lower() == "year" for c in cols)
        print(
            f"- {p.name}: shape={nrows}x{ncols}; columns={cols[:8]}{'...' if len(cols)>8 else ''}; "
            f"year_cols={year_cols[:6]}{'...' if len(year_cols)>6 else ''}; has_year={has_year_column}"
        )


def _looks_like_year_col(df: pd.DataFrame, col: str) -> bool:
    # A year column may be named 'Year' or be wide-form columns that are 19xx/20xx
    try:
        # Wide form: column header is a 4-digit year
        if isinstance(col, (int, float)) and pd.notna(col):
            c = int(col)
            return 1900 <= c <= 2100
        if isinstance(col, str):
            s = col.strip()
            if s.lower() == "year":
                return True
            if len(s) == 4 and s.isdigit():
                y = int(s)
                return 1900 <= y <= 2100
    except Exception:
        return False
    return False
