import unicodedata
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from khunter.models import KeywordRow, Snapshot
from khunter import cache

API_URL = "https://snxbest.naver.com/api/v1/snxbest/keyword/rank"

CAMBOS = [
    {"id": "diet_women50",   "category_id": "50000024", "category_name": "다이어트식품", "age_type": "WOMEN_50"},
    {"id": "diet_men50",     "category_id": "50000024", "category_name": "다이어트식품", "age_type": "MEN_50"},
    {"id": "health_women50", "category_id": "50000023", "category_name": "건강식품",     "age_type": "WOMEN_50"},
    {"id": "health_men50",   "category_id": "50000023", "category_name": "건강식품",     "age_type": "MEN_50"},
]

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

_STATUS_MAP = {"UP", "DOWN", "NEW", "SOAR", "STAY", "SAME"}


def _normalize_title(s: str) -> str:
    # NFC 정규화 + 양끝 공백 제거. 내부 공백은 유지 (DISC-05).
    return unicodedata.normalize("NFC", s).strip()


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=16),
    retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
)
def _http_get(client: httpx.Client, params: dict) -> list:
    resp = client.get(API_URL, params=params, timeout=15.0)
    resp.raise_for_status()
    return resp.json()


def fetch_cambo(cambo: dict, client: httpx.Client | None = None) -> Snapshot:
    own_client = client is None
    if own_client:
        client = httpx.Client(headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    snap = Snapshot(
        cambo_id=cambo["id"],
        age_type=cambo["age_type"],
        category_id=cambo["category_id"],
        category_name=cambo["category_name"],
        status="failed",
    )
    try:
        params = {
            "ageType": cambo["age_type"],
            "categoryId": cambo["category_id"],
            "sortType": "KEYWORD_POPULAR",
            "periodType": "DAILY",
        }
        # 6h disk cache (INFRA-05)
        cached = cache.get("naver_smartstore", params)
        if cached is not None:
            data = cached
        else:
            data = _http_get(client, params)
            cache.put("naver_smartstore", params, data)
        snap.raw_response = data
        if not isinstance(data, list) or len(data) == 0:
            snap.status = "failed"
            snap.error = f"unexpected response shape: {type(data).__name__} len={len(data) if hasattr(data, '__len__') else 'n/a'}"
            return snap

        rows = []
        for item in data:
            try:
                title = _normalize_title(item["title"])
                status_raw = item.get("status") or ""
                rows.append(KeywordRow(
                    collected_at=snap.collected_at,
                    source="naver_smartstore",
                    age_type=cambo["age_type"],
                    category_id=cambo["category_id"],
                    category_name=cambo["category_name"],
                    rank=int(item["rank"]),
                    title=title,
                    status=status_raw if status_raw in _STATUS_MAP else status_raw or "",
                    rank_fluctuation=int(item.get("rankFluctuation") or 0),
                    rank_id=str(item.get("rankId") or ""),
                    sub_category=item.get("catNm3") or item.get("catNm2") or "",
                    collector_status="success",
                ))
            except Exception as e:
                # 한 항목 파싱 실패해도 나머지는 살림 → partial 표시
                snap.error = f"row parse error: {e}"
                snap.status = "partial"
        snap.rows = rows
        if not rows:
            snap.status = "failed"
            snap.error = snap.error or "all rows failed to parse"
        elif snap.status != "partial":
            snap.status = "success"
        # row의 collector_status를 최종 상태로 통일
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
    with httpx.Client(headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
        for cambo in CAMBOS:
            snaps.append(fetch_cambo(cambo, client=client))
    return snaps
