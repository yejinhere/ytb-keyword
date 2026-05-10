"""snxbest 리뷰수 수집기 — Phase 4 SIGNAL-01.

각 (cambo × rank_id)에 대해 /api/v1/snxbest/keyword/rank/{rankId} 호출
products[]의 reviewCount를 합산해 long-format CSV로 적재.
"""
from __future__ import annotations
from datetime import datetime, timedelta, UTC
from pathlib import Path

import httpx
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from khunter import cache

API_BASE = "https://snxbest.naver.com/api/v1/snxbest/keyword/rank/{rank_id}"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
CSV_PATH = Path("data/processed/reviews_daily.csv")
COLUMNS = ["collected_at", "cambo_id", "category_id", "age_type", "rank_id", "keyword",
           "total_reviews", "n_products", "top_review_score"]


def _parse_review_count(s: str | int | None) -> int:
    """문자열 리뷰수 → int. '99999+' 같은 cap 표기 OK."""
    if s is None:
        return 0
    if isinstance(s, int):
        return s
    cleaned = str(s).replace(",", "").replace("+", "").strip()
    if not cleaned:
        return 0
    try:
        return int(cleaned)
    except ValueError:
        return 0


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
)
def _http_get(client: httpx.Client, rank_id: str, ymd: str) -> dict:
    resp = client.get(
        API_BASE.format(rank_id=rank_id),
        params={"showAd": "true", "channel": "pc.nplusstore.best.keyword.popular",
                "areaCode": "bkeypop", "ymd": ymd},
        timeout=15.0,
    )
    resp.raise_for_status()
    return resp.json()


def _try_recent_ymds(client: httpx.Client, rank_id: str, max_lookback: int = 5) -> tuple[dict, str | None]:
    """오늘 ~ 5일 전까지 ymd를 시도해서 products가 채워지는 첫 응답 반환.
    snxbest 데이터는 며칠 지연됨 (오늘 = 빈 응답이 정상)."""
    today = datetime.now(UTC).date()
    for offset in range(max_lookback + 1):
        d = today - timedelta(days=offset)
        ymd = d.strftime("%Y%m%d")
        try:
            data = _http_get(client, rank_id, ymd)
        except Exception:
            continue
        if isinstance(data, dict) and data.get("products"):
            return data, ymd
    return {}, None


def fetch_reviews_for_keywords(keyword_rows: pd.DataFrame, *, top_n: int = 10) -> pd.DataFrame:
    """keyword_rows: rank_id, keyword(=title), cambo_id, category_id, age_type 컬럼 가진 DataFrame.
    반환: long-format DataFrame (COLUMNS 스키마).
    """
    if keyword_rows.empty:
        return pd.DataFrame(columns=COLUMNS)

    rows = []
    collected_at = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")

    with httpx.Client(headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
        for _, row in keyword_rows.iterrows():
            rank_id = str(row.get("rank_id") or "")
            if not rank_id or rank_id == "nan":
                continue

            cache_key = {"rank_id": rank_id, "date": datetime.now(UTC).strftime("%Y-%m-%d"), "top_n": top_n}
            data = cache.get("snxbest_reviews", cache_key)
            if data is None:
                data, used_ymd = _try_recent_ymds(client, rank_id)
                if data:
                    cache.put("snxbest_reviews", cache_key, data)
                else:
                    continue

            products = data.get("products", []) if isinstance(data, dict) else []
            top_products = [p for p in products if not p.get("isAd")][:top_n]
            total_reviews = sum(_parse_review_count(p.get("reviewCount")) for p in top_products)
            top_review_score = 0.0
            if top_products and top_products[0].get("reviewScore"):
                try:
                    top_review_score = float(top_products[0]["reviewScore"])
                except Exception:
                    top_review_score = 0.0

            rows.append({
                "collected_at": collected_at,
                "cambo_id": row.get("cambo_id", ""),
                "category_id": str(row.get("category_id", "")),
                "age_type": row.get("age_type", ""),
                "rank_id": rank_id,
                "keyword": row.get("title", ""),
                "total_reviews": total_reviews,
                "n_products": len(top_products),
                "top_review_score": top_review_score,
            })

    return pd.DataFrame(rows, columns=COLUMNS)


def append_reviews(df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    write_header = not CSV_PATH.exists()
    df.to_csv(CSV_PATH, mode="a", header=write_header, index=False, encoding="utf-8")
    return len(df)


def load_reviews() -> pd.DataFrame:
    if not CSV_PATH.exists():
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_csv(CSV_PATH, dtype={"rank_id": str, "category_id": str}, encoding="utf-8")
