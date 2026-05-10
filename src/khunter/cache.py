"""Simple disk cache for collector responses (TTL 6h default).

INFRA-05를 만족하기 위한 외부 호출 캐시. 동일 키(url+params)를 6시간 내 재호출하면
파일에서 응답 반환 — 네트워크 변동성에 대한 retry/cache 일원화 정책의 일부.
"""
from __future__ import annotations
import hashlib
import json
import time
from pathlib import Path
from typing import Any

CACHE_ROOT = Path("data/cache")
DEFAULT_TTL = 60 * 60 * 6  # 6시간


def _key(namespace: str, payload: Any) -> str:
    raw = namespace + "::" + json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def get(namespace: str, payload: Any, ttl: int = DEFAULT_TTL) -> Any | None:
    f = CACHE_ROOT / namespace / f"{_key(namespace, payload)}.json"
    if not f.exists():
        return None
    if time.time() - f.stat().st_mtime > ttl:
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None


def put(namespace: str, payload: Any, value: Any) -> None:
    d = CACHE_ROOT / namespace
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{_key(namespace, payload)}.json"
    f.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
