import csv
from pathlib import Path
import requests

BRENT_DAILY_URL = "https://raw.githubusercontent.com/datasets/oil-prices/master/data/brent-daily.csv"


def _download_csv(url: str) -> str:
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return r.text


def download_brent_daily(out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_text = _download_csv(BRENT_DAILY_URL)
    out_path = out_dir / "brent-daily.csv"
    out_path.write_text(csv_text, encoding="utf-8")
    return out_path

