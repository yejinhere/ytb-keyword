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
    abusive: dict


def load_config(path: Path = CONFIG_PATH) -> ScoringConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ScoringConfig(
        weights=raw["weights"],
        status_score_map=raw["status_score_map"],
        noise_avg_score=raw["thresholds"]["noise_avg_score"],
        accel_min_weeks=raw["thresholds"]["accel_min_weeks"],
        seasonality_enabled=raw["seasonality"]["enabled"],
        abusive=raw.get("abusive", {"enabled": False}),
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


def score_row(row: pd.Series, config: ScoringConfig, trend_4w: float = 0.0,
              review_growth: float = 0.0) -> dict:
    """한 키워드 행에 대한 점수 컴포넌트 + 합산."""
    w = config.weights
    status_score = status_to_score(row.get("status"), row.get("rank_fluctuation", 0), config.status_score_map)
    position_score = compute_position_score(int(row.get("rank", 0)))
    fluct_abs = abs(int(row.get("rank_fluctuation") or 0))
    # 리뷰 성장률 점수: 100x 스케일 (0.05 = 5% → 5)
    review_score = max(0.0, float(review_growth)) * 100
    components = {
        "status_score": status_score * w.get("status_signal", 0),
        "fluctuation_score": (fluct_abs if row.get("status") in ("UP", "DOWN") else 0) * w.get("rank_fluctuation", 0),
        "position_score": position_score * w.get("rank_position", 0),
        "google_trends_4w": float(trend_4w) * w.get("google_trends_4w", 0),
        "review_growth_score": review_score * w.get("review_growth", 0),
    }
    raw = sum(components.values())
    return {"raw_score": raw, "components": components}


def is_abusive(row: pd.Series, review_growth: float | None, config: ScoringConfig) -> bool:
    """SIGNAL-02: 검색은 급등하는데 리뷰는 정체 → 인위 트래픽 의심.

    review_growth가 None(이전 데이터 부재)이면 판정 불가 → False.
    """
    rules = config.abusive
    if not rules.get("enabled"):
        return False
    if review_growth is None:
        return False
    status = row.get("status") or ""
    if status not in rules.get("status_in", []):
        return False
    if status == "UP" and abs(int(row.get("rank_fluctuation") or 0)) < rules.get("rank_fluctuation_min", 0):
        return False
    if review_growth >= rules.get("review_growth_max", 1.0):
        return False
    return True


def compute_keyword_scores(
    df: pd.DataFrame,
    config: ScoringConfig | None = None,
    trends_lookup: dict[str, float] | None = None,
    review_growth_lookup: dict[str, float | None] | None = None,
) -> pd.DataFrame:
    """키워드별 점수 계산.

    df: 한 스냅샷의 long-format 키워드.
    trends_lookup: keyword -> google_trends_4w_rate.
    review_growth_lookup: (keyword, source) -> review growth ratio (None이면 판정불가).
    """
    if config is None:
        config = load_config()
    if df.empty:
        empty_cols = ["raw_score", "normalized_score", "status_score", "fluctuation_score",
                      "position_score", "google_trends_4w", "review_growth_score",
                      "noise_label", "abusive_label", "review_growth"]
        return df.assign(**{c: [] for c in empty_cols})

    trends_lookup = trends_lookup or {}
    review_growth_lookup = review_growth_lookup or {}
    rows = []
    for _, row in df.iterrows():
        kw = row.get("title")
        src = row.get("source")
        rg = review_growth_lookup.get((kw, src))
        s = score_row(row, config, trend_4w=trends_lookup.get(kw, 0.0), review_growth=(rg or 0.0))
        rec = {
            "title": kw,
            "source": src,
            "rank": row.get("rank"),
            "raw_score": s["raw_score"],
            "review_growth": rg,
            "abusive_label": is_abusive(row, rg, config),
            **s["components"],
        }
        rows.append(rec)
    out = pd.DataFrame(rows)
    if not out.empty:
        out["normalized_score"] = out.groupby("source")["raw_score"].transform(
            lambda x: 100 * (x - x.min()) / (x.max() - x.min()) if x.max() != x.min() else 50.0
        )
        out["noise_label"] = out["normalized_score"] < config.noise_avg_score
    return out


def compute_review_growth_lookup(reviews_df: pd.DataFrame, source: str = "naver_smartstore",
                                 min_history_days: int = 1) -> dict[tuple[str, str], float | None]:
    """reviews_daily.csv → {(keyword, source): growth_ratio} or None.

    growth_ratio = (today_reviews - prev_reviews) / max(1, prev_reviews)
    이전 데이터가 없으면 None (라벨 판정 불가).
    """
    if reviews_df.empty:
        return {}
    out: dict[tuple[str, str], float | None] = {}
    # 키워드별로 collected_at 기준 정렬, 각 cambo_id 안에서 최근/직전 합산
    rdf = reviews_df.copy()
    rdf["date"] = rdf["collected_at"].astype(str).str[:10]
    # 같은 키워드가 여러 cambo에 있을 수 있음 — 키워드 단위로 합산
    daily = rdf.groupby(["keyword", "date"], as_index=False)["total_reviews"].sum()
    for kw, grp in daily.groupby("keyword"):
        grp = grp.sort_values("date")
        if len(grp) < min_history_days + 1:
            out[(kw, source)] = None
            continue
        today_val = float(grp.iloc[-1]["total_reviews"])
        prev_val = float(grp.iloc[-2]["total_reviews"])
        if prev_val <= 0:
            out[(kw, source)] = None
            continue
        out[(kw, source)] = (today_val - prev_val) / prev_val
    return out
