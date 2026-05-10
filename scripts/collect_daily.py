"""Daily collection CLI — 모든 시드 소스. Usage: uv run python scripts/collect_daily.py"""
import json
import sys
import time
from datetime import datetime, UTC
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from khunter.collectors import naver_best, naver_datalab
from khunter.collectors import google_trends, snxbest_reviews
from khunter.repositories.snapshot_repo import append_snapshots, load_all

LOG_PATH = ROOT / "data" / "logs" / "collect.log"
RAW_DIR = ROOT / "data" / "raw"


def _dump_raw(source: str, snaps):
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    out_dir = RAW_DIR / source
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        s.cambo_id: {
            "status": s.status,
            "error": s.error,
            "collected_at": s.collected_at,
            "raw_response": s.raw_response,
        }
        for s in snaps
    }
    (out_dir / f"{today}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main() -> int:
    started = time.time()
    all_snaps = []

    # 1) 네이버 스마트스토어 베스트 (4 캠브)
    snx = naver_best.fetch_all_cambos()
    _dump_raw("naver", snx)
    all_snaps.extend(snx)

    # 2) 네이버 데이터랩 쇼핑인사이트 (4 캠브)
    dl = naver_datalab.fetch_all_cambos()
    _dump_raw("datalab", dl)
    all_snaps.extend(dl)

    duration = time.time() - started

    n_rows = append_snapshots(all_snaps)

    # 3) Google Trends — best-effort. 실패해도 진행.
    df = load_all()
    unique_kws = sorted(set(df["title"].dropna().tolist())) if not df.empty else []
    trends = google_trends.fetch_keyword_trends(unique_kws[:40])
    n_trend_rows = google_trends.append_trends_csv(trends)
    print(f"google_trends: status={trends['status']} rows={n_trend_rows} error={trends.get('error')}")

    # 4) snxbest 리뷰수 (Phase 4 SIGNAL-01) — snxbest 캠브의 가장 최근 스냅샷에서 rank_id 가져옴
    snx_latest = df[
        (df["source"] == "naver_smartstore")
        & (df["collected_at"] == df[df["source"] == "naver_smartstore"]["collected_at"].max())
    ].copy() if not df.empty else df
    if not snx_latest.empty:
        # 컬럼명 매핑: snapshot_repo는 cambo_id 없음 → cambo_id 합성
        snx_latest["cambo_id"] = snx_latest.apply(
            lambda r: f"{'diet' if r['category_id'] == '50000024' else 'health'}_{r['age_type'].lower()}",
            axis=1,
        )
        rev_df = snxbest_reviews.fetch_reviews_for_keywords(snx_latest, top_n=10)
        n_rev_rows = snxbest_reviews.append_reviews(rev_df)
        print(f"snxbest_reviews: rows={n_rev_rows}")
    else:
        n_rev_rows = 0

    success = [s.cambo_id for s in all_snaps if s.status == "success"]
    partial = [s.cambo_id for s in all_snaps if s.status == "partial"]
    failed = [s.cambo_id for s in all_snaps if s.status == "failed"]
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    log_line = (
        f"{ts} rows={n_rows} success={success} partial={partial} failed={failed} "
        f"duration={duration:.2f}s"
    )
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(log_line + "\n")
    print(log_line)

    return 0 if (success or partial) else 2


if __name__ == "__main__":
    raise SystemExit(main())
