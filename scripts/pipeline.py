#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

from downloaders import oil_prices
from pdf_utils import extract_pdf_tables, summarize_extracted_tables
from combine import combine_oil_with_energy
from plot import plot_combined, plot_scatter_with_regression
from stats import compute_stats, save_stats
import json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def cmd_download_oil(args: argparse.Namespace):
    out_dir = DATA / "raw" / "oil"
    out_dir.mkdir(parents=True, exist_ok=True)
    oil_prices.download_brent_daily(out_dir)
    print(f"Downloaded oil prices to: {out_dir}")


def cmd_extract_pdf(args: argparse.Namespace):
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"PDF not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)
    out_dir = DATA / "extracted"
    out_dir.mkdir(parents=True, exist_ok=True)
    extract_pdf_tables(pdf_path, out_dir, pages=args.pages)
    print(f"Extracted tables to: {out_dir}")


def cmd_summarize(args: argparse.Namespace):
    extracted_dir = DATA / "extracted"
    if not extracted_dir.exists():
        print("No extracted tables found. Run extract-pdf first.", file=sys.stderr)
        sys.exit(2)
    summarize_extracted_tables(extracted_dir)


def cmd_combine(args: argparse.Namespace):
    raw_oil = DATA / "raw" / "oil" / "brent-daily.csv"
    extracted_dir = DATA / "extracted"
    out_dir = DATA / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Load defaults if requested
    table = args.table
    row_label = args.row_label
    column = args.column
    if getattr(args, "use_defaults", False):
        cfg_path = (ROOT / "config" / "defaults.json")
        if cfg_path.exists():
            cfg = json.loads(cfg_path.read_text())
            table = table or cfg.get("table")
            row_label = row_label or cfg.get("row_label")
            column = column or cfg.get("column")
    combined = combine_oil_with_energy(
        raw_oil,
        extracted_dir,
        out_dir,
        table_name=table,
        row_label_hint=row_label,
        column_hint=column,
    )
    if combined is None:
        print(
            "No suitable energy table found to combine. See summary above and adjust detector.",
            file=sys.stderr,
        )
        sys.exit(3)
    print(f"Combined dataset written to: {combined}")


def cmd_plot(args: argparse.Namespace):
    processed = DATA / "processed" / "combined.csv"
    if not processed.exists():
        print("No combined dataset found. Run 'combine' first.", file=sys.stderr)
        sys.exit(4)
    out_dir = DATA / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "combined.png"
    plot_combined(processed, out_path, normalize=args.normalize)
    print(f"Figure written to: {out_path}")

    # Also produce scatter with regression and stats CSV if requested
    if getattr(args, "scatter", False):
        out_scatter = DATA / "figures" / "scatter_regression.png"
        plot_scatter_with_regression(processed, out_scatter)
        print(f"Scatter with regression: {out_scatter}")


def main():
    parser = argparse.ArgumentParser(description="Energy + Oil data pipeline")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_dl = sub.add_parser("download-oil", help="Download Brent daily prices")
    p_dl.set_defaults(func=cmd_download_oil)

    p_pdf = sub.add_parser("extract-pdf", help="Extract tables from PDF")
    p_pdf.add_argument("pdf", help="Path to local PDF file")
    p_pdf.add_argument("--pages", default="all", help="Pages selector (e.g., '1-10,15')")
    p_pdf.set_defaults(func=cmd_extract_pdf)

    p_sum = sub.add_parser("summarize-tables", help="Summarize extracted tables")
    p_sum.set_defaults(func=cmd_summarize)

    p_comb = sub.add_parser("combine", help="Combine annual price with energy table")
    p_comb.add_argument("--table", help="Specific extracted table filename (e.g., pdf_table_p25_0.csv)")
    p_comb.add_argument("--row-label", help="Row label hint for wide tables (e.g., 'world' or 'Total world')")
    p_comb.add_argument("--column", help="Column hint for long tables with a 'year' column (e.g., 'world' or 'Total')")
    p_comb.add_argument("--use-defaults", action="store_true", help="Use defaults from config/defaults.json unless overridden")
    p_comb.set_defaults(func=cmd_combine)

    p_plot = sub.add_parser("plot", help="Plot combined dataset")
    p_plot.add_argument("--scatter", action="store_true", help="Also output scatter with regression line")
    p_plot.add_argument("--normalize", choices=["none", "zscore", "minmax"], default="none", help="Normalize both series for comparability")
    p_plot.set_defaults(func=cmd_plot)

    p_an = sub.add_parser("analyze", help="Compute correlation and regression stats + scatter plot")
    def _cmd_analyze(_args: argparse.Namespace):
        processed = DATA / "processed" / "combined.csv"
        if not processed.exists():
            print("No combined dataset found. Run 'combine' first.", file=sys.stderr)
            sys.exit(5)
        stats = compute_stats(processed)
        out_csv = DATA / "processed" / "stats.csv"
        save_stats(stats, out_csv)
        out_scatter = DATA / "figures" / "scatter_regression.png"
        out_scatter.parent.mkdir(parents=True, exist_ok=True)
        plot_scatter_with_regression(processed, out_scatter)
        print(f"Stats written to: {out_csv}\nScatter figure: {out_scatter}")
    p_an.set_defaults(func=_cmd_analyze)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
