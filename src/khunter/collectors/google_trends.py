"""Google Trends collector — best-effort. 429/차단 시 실패하고 다른 신호로 진행 (PITFALLS Pitfall 3).

전략:
  - pytrends.TrendReq, geo='KR', timeframe='today 3-m' (12주)
  - 5개 한도 + 앵커 키워드("오메가3" 같은 stable 단어)로 batch 정규화 (TREND-02)
  - 실패 시 status=failed, rows=[], error에 사유. 호출자는 무시하고 진행.
"""
from __future__ import annotations
import time
import unicodedata
from datetime import datetime, UTC
from pathlib import Path

import pandas as pd

from khunter import cache

ANCHOR = "오메가3"  # 50대 건강식품 도메인에서 안정적으로 검색되는 baseline
GEO = "KR"
TIMEFRAME = "today 3-m"
BATCH_SIZE = 4  # 4 + anchor = 5 (pytrends 한도)
INTER_BATCH_DELAY = 6.0  # 초


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s).strip()


def fetch_keyword_trends(keywords: list[str]) -> dict:
    """반환: {
        'status': 'success'|'partial'|'failed',
        'error': str|None,
        'collected_at': iso,
        'series': {keyword: [{'date': iso, 'value': int}, ...] },
        'rate_4w': {keyword: float},
    }
    """
    keywords = [_nfc(k) for k in keywords if k and _nfc(k) != ANCHOR]
    keywords = list(dict.fromkeys(keywords))  # dedupe, 순서 보존
    result = {
        "status": "failed",
        "error": None,
        "collected_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "series": {},
        "rate_4w": {},
    }
    if not keywords:
        result["status"] = "success"
        return result

    # 캐시 키: 키워드 set + 날짜
    cache_key = {"keywords": sorted(keywords), "geo": GEO, "timeframe": TIMEFRAME, "date": datetime.now(UTC).strftime("%Y-%m-%d")}
    cached = cache.get("google_trends", cache_key, ttl=60 * 60 * 6)
    if cached is not None:
        return cached

    try:
        from pytrends.request import TrendReq  # type: ignore
    except Exception as e:
        result["error"] = f"pytrends import failed: {e}"
        cache.put("google_trends", cache_key, result)
        return result

    try:
        tr = TrendReq(hl="ko-KR", tz=540, timeout=(5, 15))
    except Exception as e:
        result["error"] = f"TrendReq init failed: {e}"
        cache.put("google_trends", cache_key, result)
        return result

    successful_keywords: list[str] = []
    for batch_idx in range(0, len(keywords), BATCH_SIZE):
        batch = keywords[batch_idx:batch_idx + BATCH_SIZE]
        payload = [ANCHOR] + batch
        try:
            tr.build_payload(payload, geo=GEO, timeframe=TIMEFRAME)
            df = tr.interest_over_time()
        except Exception as e:
            result["error"] = f"batch {batch_idx} failed: {type(e).__name__}: {e}"
            # 첫 batch가 막히면 보통 다음도 막힘 — fail fast
            if batch_idx == 0:
                cache.put("google_trends", cache_key, result)
                return result
            continue
        if df is None or df.empty:
            continue
        for kw in batch:
            if kw not in df.columns:
                continue
            series = df[kw].dropna().reset_index()
            series.columns = ["date", "value"]
            result["series"][kw] = [
                {"date": d.date().isoformat(), "value": int(v)} for d, v in zip(series["date"], series["value"])
            ]
            # 4주 상승률 (마지막 7일 평균 vs 직전 21일 평균)
            values = series["value"].tolist()
            if len(values) >= 8:
                recent = pd.Series(values[-7:]).mean()
                older = pd.Series(values[-28:-7]).mean() if len(values) >= 28 else pd.Series(values[:-7]).mean()
                if older > 0:
                    result["rate_4w"][kw] = float((recent - older) / older * 100)
                else:
                    result["rate_4w"][kw] = 0.0
            successful_keywords.append(kw)
        time.sleep(INTER_BATCH_DELAY)

    if successful_keywords:
        result["status"] = "success" if len(successful_keywords) == len(keywords) else "partial"
        result["error"] = None if result["status"] == "success" else result["error"]
    cache.put("google_trends", cache_key, result)
    return result


def append_trends_csv(trends: dict, path: Path = Path("data/processed/trends_daily.csv")) -> int:
    """series를 long-format CSV에 append. 반환: 추가된 행 수."""
    if not trends.get("series"):
        return 0
    rows = []
    for kw, series in trends["series"].items():
        for pt in series:
            rows.append({
                "collected_at": trends["collected_at"],
                "keyword": kw,
                "bucket_date": pt["date"],
                "value": pt["value"],
                "geo": GEO,
                "source": "google_trends",
            })
    if not rows:
        return 0
    df = pd.DataFrame(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists()
    df.to_csv(path, mode="a", header=write_header, index=False, encoding="utf-8")
    return len(df)
