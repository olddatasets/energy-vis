from __future__ import annotations

from pathlib import Path

import pandas as pd
import matplotlib
import numpy as np

# Use a non-interactive backend for CLI environments
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _normalize_series(s: pd.Series, mode: str) -> pd.Series:
    if mode == "zscore":
        mu, sigma = s.mean(), s.std(ddof=0)
        return (s - mu) / sigma if sigma and np.isfinite(sigma) else s * 0
    if mode == "minmax":
        mn, mx = s.min(), s.max()
        rng = mx - mn
        return (s - mn) / rng if rng else s * 0
    return s


def plot_combined(csv_path: Path, out_path: Path, normalize: str = "none") -> Path:
    df = pd.read_csv(csv_path)
    if not {"year", "brent_avg_usd", "energy_value"}.issubset(df.columns):
        raise ValueError("combined.csv missing required columns")
    df = df.sort_values("year")

    fig, ax1 = plt.subplots(figsize=(9, 5.5))
    color1 = "tab:blue"
    color2 = "tab:green"

    ax1.set_xlabel("Year")
    y1 = df["brent_avg_usd"]
    y2 = df["energy_value"]
    label1 = "Brent avg (USD)"
    label2 = "Energy value (units)"
    if normalize in {"zscore", "minmax"}:
        y1 = _normalize_series(y1.astype(float), normalize)
        y2 = _normalize_series(y2.astype(float), normalize)
        label1 = f"Brent avg ({normalize})"
        label2 = f"Energy value ({normalize})"

    ax1.set_ylabel(label1, color=color1)
    ax1.plot(df["year"], y1, color=color1, marker="o", label="Brent avg")
    ax1.tick_params(axis="y", labelcolor=color1)

    ax2 = ax1.twinx()
    ax2.set_ylabel(label2, color=color2)
    ax2.plot(df["year"], y2, color=color2, marker="s", linestyle="--", label="Energy value")
    ax2.tick_params(axis="y", labelcolor=color2)

    # Title and grid
    corr = df[["brent_avg_usd", "energy_value"]].corr().iloc[0, 1]
    title = f"Oil Price vs Energy Series (r={corr:.2f})"
    ax1.set_title(title)
    ax1.grid(True, linestyle=":", alpha=0.4)

    # Legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_scatter_with_regression(csv_path: Path, out_path: Path) -> Path:
    df = pd.read_csv(csv_path)
    x = df["brent_avg_usd"].astype(float)
    y = df["energy_value"].astype(float)
    # Regression
    if len(df) >= 2:
        a, b = np.polyfit(x, y, deg=1)
    else:
        a, b = float("nan"), float("nan")

    fig, ax = plt.subplots(figsize=(7.5, 5.0))
    ax.scatter(x, y, color="tab:purple", alpha=0.8, label="Years")
    # Annotate points with year
    for _, row in df.iterrows():
        ax.annotate(str(int(row["year"])), (row["brent_avg_usd"], row["energy_value"]), fontsize=8, alpha=0.7)
    # Regression line
    if np.isfinite(a) and np.isfinite(b):
        xs = pd.Series(sorted(x.to_list()))
        ax.plot(xs, a * xs + b, color="tab:orange", label=f"OLS: y={a:.2f}x+{b:.0f}")
    ax.set_xlabel("Brent avg (USD)")
    ax.set_ylabel("Energy value (units)")
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.legend(loc="best")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path
