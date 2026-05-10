"""Pure scoring functions — I/O 없음, 단위 테스트 100% 가능.

스코어 인터페이스(SCORE-04 동결):
  compute_keyword_scores(df, weights, trend_history) -> DataFrame
  반환 컬럼: keyword, raw_score, normalized_score, components{...}, label

components(투명성):
  status_score:    snxbest UP/DOWN/NEW/SOAR × weight.status_signal
  fluctuation_score: rank_fluctuation 절대값 (UP/DOWN 부호) × weight.rank_fluctuation
  position_score:  21 - rank (1위=20, 20위=1) × weight.rank_position
  google_trends_4w: 0.0 (Phase 3에서 best-effort, 실패 시 0)
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml


CONFIG_PATH = Path("config/weights.yaml")


@dataclass
class ScoringConfig:
    weights: dict
    status_score_map: dict
    noise_avg_score: float
    accel_min_weeks: int
    seasonality_enabled: bool


def load_config(path: Path = CONFIG_PATH) -> ScoringConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ScoringConfig(
        weights=raw["weights"],
        status_score_map=raw["status_score_map"],
        noise_avg_score=raw["thresholds"]["noise_avg_score"],
        accel_min_weeks=raw["thresholds"]["accel_min_weeks"],
        seasonality_enabled=raw["seasonality"]["enabled"],
    )


def status_to_score(status: str | None, fluctuation: int, status_map: dict) -> float:
    """snxbest status 텍스트를 점수로. NEW는 fluctuation과 무관하게 2점, UP/DOWN은 ±1 × |fluct|."""
    if not status:
        return 0.0
    base = status_map.get(status, 0.0)
    if status in ("UP", "DOWN"):
        return base * abs(int(fluctuation or 0))
    return base


def compute_position_score(rank: int) -> float:
    """1위=20, 20위=1. 외부면 0."""
    if rank is None or rank < 1 or rank > 20:
        return 0.0
    return float(21 - int(rank))


def compute_4w_rate(values: list[float]) -> float:
    """7일 이동평균 1차 미분 (SCORE-01).

    values: 시간순(오래된 → 최신) 일별 값. 28개 미만이면 짧은 윈도우로 가능한 만큼.
    반환: (최신 7일 평균 - 직전 21일 평균) / max(1, 직전 21일 평균) × 100
    """
    if not values or len(values) < 8:
        return 0.0
    series = pd.Series(values)
    smoothed = series.rolling(window=7, min_periods=3).mean().dropna()
    if len(smoothed) < 8:
        return 0.0
    recent = smoothed.iloc[-1]
    older = smoothed.iloc[:-1].mean()
    if older == 0:
        return 0.0
    return float((recent - older) / older * 100)


def compute_acceleration(values: list[float], min_weeks: int) -> float | None:
    """2차 미분 (SCORE-02). 데이터 < min_weeks 주이면 None 반환 (UI에서 미표시)."""
    if not values or len(values) < min_weeks * 7:
        return None
    series = pd.Series(values)
    smoothed = series.rolling(window=7, min_periods=3).mean().dropna()
    if len(smoothed) < 14:
        return None
    diff1 = smoothed.diff().dropna()
    diff2 = diff1.diff().dropna()
    if diff2.empty:
        return None
    return float(diff2.iloc[-7:].mean())


def score_row(row: pd.Series, config: ScoringConfig, trend_4w: float = 0.0) -> dict:
    """한 키워드 행에 대한 점수 컴포넌트 + 합산."""
    w = config.weights
    status_score = status_to_score(row.get("status"), row.get("rank_fluctuation", 0), config.status_score_map)
    position_score = compute_position_score(int(row.get("rank", 0)))
    fluct_abs = abs(int(row.get("rank_fluctuation") or 0))
    # status가 있는 경우만 fluctuation을 별도 component로 (방향성은 status가 가짐)
    components = {
        "status_score": status_score * w.get("status_signal", 0),
        "fluctuation_score": (fluct_abs if row.get("status") in ("UP", "DOWN") else 0) * w.get("rank_fluctuation", 0),
        "position_score": position_score * w.get("rank_position", 0),
        "google_trends_4w": float(trend_4w) * w.get("google_trends_4w", 0),
    }
    raw = sum(components.values())
    return {"raw_score": raw, "components": components}


def compute_keyword_scores(
    df: pd.DataFrame,
    config: ScoringConfig | None = None,
    trends_lookup: dict[str, float] | None = None,
) -> pd.DataFrame:
    """키워드별 점수 계산.

    df: 한 스냅샷의 long-format 키워드 (rank, status, rank_fluctuation, title, source, ...).
    trends_lookup: keyword -> google_trends_4w_rate (없으면 0).
    """
    if config is None:
        config = load_config()
    if df.empty:
        return df.assign(raw_score=[], normalized_score=[], status_score=[], fluctuation_score=[], position_score=[], google_trends_4w=[], noise_label=[])

    trends_lookup = trends_lookup or {}
    rows = []
    for _, row in df.iterrows():
        s = score_row(row, config, trend_4w=trends_lookup.get(row.get("title"), 0.0))
        rec = {
            "title": row.get("title"),
            "source": row.get("source"),
            "rank": row.get("rank"),
            "raw_score": s["raw_score"],
            **s["components"],
        }
        rows.append(rec)
    out = pd.DataFrame(rows)
    # 정규화: source 단위로 0-100 (각 소스의 max로 나눔)
    if not out.empty:
        out["normalized_score"] = out.groupby("source")["raw_score"].transform(
            lambda x: 100 * (x - x.min()) / (x.max() - x.min()) if x.max() != x.min() else 50.0
        )
        out["noise_label"] = out["normalized_score"] < config.noise_avg_score
    return out
