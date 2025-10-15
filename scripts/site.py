#!/usr/bin/env python3
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from combine import combine_oil_with_energy
from plot import plot_combined, plot_scatter_with_regression
from stats import compute_stats, save_stats

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DOCS = ROOT / "docs"


def ensure_assets():
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)


def export_site_assets():
    ensure_assets()
    processed = DATA / "processed" / "combined.csv"
    if not processed.exists():
        raw_oil = DATA / "raw" / "oil" / "brent-daily.csv"
        extracted_dir = DATA / "extracted"
        (DATA / "processed").mkdir(parents=True, exist_ok=True)
        combine_oil_with_energy(raw_oil, extracted_dir, DATA / "processed")

    # Plots
    fig_dir = DATA / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plot_combined(processed, fig_dir / "combined.png", normalize="zscore")
    plot_scatter_with_regression(processed, fig_dir / "scatter_regression.png")

    # Stats
    stats = compute_stats(processed)
    out_stats = DATA / "processed" / "stats.csv"
    save_stats(stats, out_stats)

    # Copy assets into docs
    targets = [
        (processed, DOCS / "assets" / "combined.csv"),
        (DATA / "processed" / "combined.meta.json", DOCS / "assets" / "combined.meta.json"),
        (out_stats, DOCS / "assets" / "stats.csv"),
        (fig_dir / "combined.png", DOCS / "assets" / "combined.png"),
        (fig_dir / "scatter_regression.png", DOCS / "assets" / "scatter_regression.png"),
    ]
    for src, dst in targets:
        if src.exists():
            shutil.copy2(src, dst)


def main():
    export_site_assets()
    print("Site assets exported to docs/assets")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)

