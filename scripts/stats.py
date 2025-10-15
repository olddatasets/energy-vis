from __future__ import annotations

from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd


def compute_stats(combined_csv: Path) -> Dict[str, float]:
    df = pd.read_csv(combined_csv)
    x = df["brent_avg_usd"].astype(float).to_numpy()
    y = df["energy_value"].astype(float).to_numpy()
    # Pearson correlation
    r = float(np.corrcoef(x, y)[0, 1]) if len(x) >= 2 else float("nan")
    # Simple linear regression (y = a*x + b)
    if len(x) >= 2:
        a, b = np.polyfit(x, y, deg=1)
    else:
        a, b = float("nan"), float("nan")
    # R^2
    if len(x) >= 2:
        y_hat = a * x + b
        ss_res = float(np.sum((y - y_hat) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot != 0 else float("nan")
    else:
        r2 = float("nan")
    return {"pearson_r": r, "slope": float(a), "intercept": float(b), "r2": r2}


def save_stats(stats: Dict[str, float], out_csv: Path) -> Path:
    df = pd.DataFrame([stats])
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return out_csv

