"""Daily collection CLI. Usage: uv run python scripts/collect_daily.py"""
import json
import sys
import time
from datetime import datetime, UTC
from pathlib import Path

# src layout 처리: 패키지 import path 추가
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from khunter.collectors.naver_best import fetch_all_cambos
from khunter.repositories.snapshot_repo import append_snapshots

LOG_PATH = ROOT / "data" / "logs" / "collect.log"
RAW_DIR = ROOT / "data" / "raw" / "naver"


def main() -> int:
    started = time.time()
    snaps = fetch_all_cambos()
    duration = time.time() - started

    # raw 보존
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_dump = {
        s.cambo_id: {
            "status": s.status,
            "error": s.error,
            "collected_at": s.collected_at,
            "raw_response": s.raw_response,
        }
        for s in snaps
    }
    raw_file = RAW_DIR / f"{today}.json"
    raw_file.write_text(json.dumps(raw_dump, ensure_ascii=False, indent=2), encoding="utf-8")

    # CSV append
    n_rows = append_snapshots(snaps)

    # 로깅
    success = [s.cambo_id for s in snaps if s.status == "success"]
    partial = [s.cambo_id for s in snaps if s.status == "partial"]
    failed = [s.cambo_id for s in snaps if s.status == "failed"]
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    log_line = (
        f"{ts} "
        f"rows={n_rows} success={success} partial={partial} failed={failed} "
        f"duration={duration:.2f}s"
    )
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(log_line + "\n")
    print(log_line)

    # exit code: 모두 실패면 비0
    return 0 if (success or partial) else 2


if __name__ == "__main__":
    raise SystemExit(main())
