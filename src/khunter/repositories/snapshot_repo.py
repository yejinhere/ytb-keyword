from dataclasses import asdict
from pathlib import Path
import pandas as pd

from khunter.models import Snapshot

CSV_PATH = Path("data/processed/naver_daily.csv")
COLUMNS = [
    "collected_at", "source", "age_type", "category_id", "category_name",
    "rank", "title", "status", "rank_fluctuation", "rank_id", "sub_category",
    "collector_status",
]


def append_snapshots(snapshots: list[Snapshot]) -> int:
    """모든 snapshot의 rows를 long-format CSV에 append. 반환: 추가된 행 수."""
    rows = []
    for snap in snapshots:
        for r in snap.rows:
            rows.append(asdict(r))
    if not rows:
        return 0
    df = pd.DataFrame(rows, columns=COLUMNS)
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    write_header = not CSV_PATH.exists()
    df.to_csv(CSV_PATH, mode="a", header=write_header, index=False, encoding="utf-8")
    return len(df)


def load_all() -> pd.DataFrame:
    if not CSV_PATH.exists():
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_csv(CSV_PATH, dtype={"category_id": str, "rank_id": str}, encoding="utf-8")


def latest_run_meta() -> dict:
    """가장 최근 collected_at별로 캠브 status 요약."""
    df = load_all()
    if df.empty:
        return {"last_collected_at": None, "cambos": []}
    last_ts = df["collected_at"].max()
    last_run = df[df["collected_at"] == last_ts]
    cambos = (
        last_run.groupby(["category_name", "age_type"])["collector_status"]
        .first()
        .reset_index()
        .to_dict(orient="records")
    )
    return {"last_collected_at": last_ts, "cambos": cambos}
