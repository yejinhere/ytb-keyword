"""Naver DataLab Shopping Insight 인기검색어 collector.

API: POST https://datalab.naver.com/shoppingInsight/getCategoryKeywordRank.naver
form: cid, timeUnit=date, startDate, endDate, age=50, gender=f|m, device='', page=1, count=20
응답: {ranks: [{rank, keyword, linkId}, ...]}
"""
from __future__ import annotations
import unicodedata
from datetime import datetime, timedelta, UTC

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from khunter.models import KeywordRow, Snapshot
from khunter import cache

API_URL = "https://datalab.naver.com/shoppingInsight/getCategoryKeywordRank.naver"
PAGE_URL = "https://datalab.naver.com/shoppingInsight/sCategory.naver"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

CAMBOS = [
    {"id": "datalab_health_women50", "category_id": "50000023", "category_name": "건강식품",     "age_type": "WOMEN_50", "gender": "f"},
    {"id": "datalab_health_men50",   "category_id": "50000023", "category_name": "건강식품",     "age_type": "MEN_50",   "gender": "m"},
    {"id": "datalab_diet_women50",   "category_id": "50000024", "category_name": "다이어트식품", "age_type": "WOMEN_50", "gender": "f"},
    {"id": "datalab_diet_men50",     "category_id": "50000024", "category_name": "다이어트식품", "age_type": "MEN_50",   "gender": "m"},
]


def _normalize(s: str) -> str:
    return unicodedata.normalize("NFC", s).strip()


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=16),
    retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
)
def _post(client: httpx.Client, form: dict) -> dict:
    resp = client.post(
        API_URL,
        data=form,
        headers={
            "Referer": PAGE_URL,
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "*/*",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    return resp.json()


def fetch_cambo(cambo: dict, client: httpx.Client | None = None, *, days: int = 30) -> Snapshot:
    own_client = client is None
    if own_client:
        client = httpx.Client(
            headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"},
            follow_redirects=True,
        )
    snap = Snapshot(
        cambo_id=cambo["id"],
        age_type=cambo["age_type"],
        category_id=cambo["category_id"],
        category_name=cambo["category_name"],
        status="failed",
    )
    try:
        end = datetime.now(UTC).date()
        start = end - timedelta(days=days)
        form = {
            "cid": cambo["category_id"],
            "timeUnit": "date",
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "age": "50",
            "gender": cambo["gender"],
            "device": "",
            "page": "1",
            "count": "20",
        }

        # 6h disk cache (INFRA-05)
        cached = cache.get("naver_datalab", form)
        if cached is not None:
            data = cached
        else:
            # cookies/세션을 위해 페이지 GET 1회 (실측: UA 충분, 하지만 안전을 위해)
            try:
                client.get(PAGE_URL, timeout=10.0)
            except httpx.HTTPError:
                pass  # GET 실패해도 POST 시도
            data = _post(client, form)
            cache.put("naver_datalab", form, data)

        snap.raw_response = data
        if data.get("returnCode") != 0 or not isinstance(data.get("ranks"), list):
            snap.status = "failed"
            snap.error = f"unexpected response: returnCode={data.get('returnCode')} message={data.get('message')}"
            return snap

        rows = []
        for item in data["ranks"]:
            try:
                rows.append(KeywordRow(
                    collected_at=snap.collected_at,
                    source="naver_datalab",
                    age_type=cambo["age_type"],
                    category_id=cambo["category_id"],
                    category_name=cambo["category_name"],
                    rank=int(item["rank"]),
                    title=_normalize(item["keyword"]),
                    status="",            # datalab 미제공
                    rank_fluctuation=0,   # datalab 미제공
                    rank_id="",           # datalab 미제공
                    sub_category="",      # datalab 미제공
                    collector_status="success",
                ))
            except Exception as e:
                snap.error = f"row parse error: {e}"
                snap.status = "partial"
        snap.rows = rows
        if not rows:
            snap.status = "failed"
            snap.error = snap.error or "no ranks"
        elif snap.status != "partial":
            snap.status = "success"
        for r in snap.rows:
            r.collector_status = snap.status
        return snap
    except Exception as e:
        snap.status = "failed"
        snap.error = f"{type(e).__name__}: {e}"
        return snap
    finally:
        if own_client:
            client.close()


def fetch_all_cambos() -> list[Snapshot]:
    snaps = []
    with httpx.Client(
        headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"},
        follow_redirects=True,
    ) as client:
        for cambo in CAMBOS:
            snaps.append(fetch_cambo(cambo, client=client))
    return snaps
