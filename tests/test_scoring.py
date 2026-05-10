"""스코어링 합산 로직 회귀 테스트 — Phase 3 SCORE-04 인터페이스 동결."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from khunter.scoring import (
    ScoringConfig, status_to_score, compute_position_score,
    compute_4w_rate, compute_acceleration, score_row, compute_keyword_scores,
    is_abusive, compute_review_growth_lookup,
)

CONFIG = ScoringConfig(
    weights={"status_signal": 1.0, "rank_fluctuation": 0.4, "rank_position": 0.3,
             "google_trends_4w": 0.1, "review_growth": 0.5},
    status_score_map={"UP": 1.0, "DOWN": -1.0, "NEW": 2.0, "SOAR": 3.0, "STAY": 0.0, "SAME": 0.0},
    noise_avg_score=30,
    accel_min_weeks=8,
    seasonality_enabled=False,
    abusive={"enabled": True, "status_in": ["SOAR", "UP"], "rank_fluctuation_min": 5,
             "review_growth_max": 0.02, "min_history_days": 2},
)


def test_status_to_score_up_with_fluctuation():
    assert status_to_score("UP", 3, CONFIG.status_score_map) == 3.0
    assert status_to_score("DOWN", 5, CONFIG.status_score_map) == -5.0


def test_status_to_score_new_is_constant():
    assert status_to_score("NEW", 0, CONFIG.status_score_map) == 2.0
    assert status_to_score("NEW", 999, CONFIG.status_score_map) == 2.0


def test_status_to_score_unknown_returns_zero():
    assert status_to_score(None, 5, CONFIG.status_score_map) == 0.0
    assert status_to_score("", 5, CONFIG.status_score_map) == 0.0
    assert status_to_score("WHATEVER", 5, CONFIG.status_score_map) == 0.0


def test_position_score_descending():
    assert compute_position_score(1) == 20
    assert compute_position_score(20) == 1
    assert compute_position_score(0) == 0
    assert compute_position_score(21) == 0


def test_4w_rate_short_series_returns_zero():
    assert compute_4w_rate([1, 2, 3]) == 0.0


def test_4w_rate_rising_series_positive():
    # 28 days: 첫 21 = 평탄, 마지막 7 = 큰 값
    series = [10] * 21 + [50] * 7
    rate = compute_4w_rate(series)
    assert rate > 50  # 큰 폭 상승


def test_acceleration_disabled_when_short():
    assert compute_acceleration([1] * 30, min_weeks=8) is None  # 30일 < 56일
    assert compute_acceleration([1] * 60, min_weeks=8) is not None  # 60일 ≥ 56일


def test_score_row_combines_components():
    row = pd.Series({"rank": 1, "status": "SOAR", "rank_fluctuation": 8, "title": "t", "source": "s"})
    out = score_row(row, CONFIG, trend_4w=10.0)
    # status: 3.0 × 1.0 = 3.0
    # fluctuation: 0 (status가 SOAR이라 fluctuation은 별도 추가 안 함)
    # position: (21-1) × 0.3 = 6.0
    # google: 10 × 0.1 = 1.0
    expected_raw = 3.0 + 0.0 + 6.0 + 1.0
    assert abs(out["raw_score"] - expected_raw) < 1e-9


def test_score_row_up_with_fluctuation_doubles_count():
    row = pd.Series({"rank": 5, "status": "UP", "rank_fluctuation": 4, "title": "t", "source": "s"})
    out = score_row(row, CONFIG, trend_4w=0.0)
    # status: UP × |4| = 4 × 1.0 = 4.0
    # fluctuation extra: |4| × 0.4 = 1.6 (UP/DOWN만 fluctuation을 별도 component로)
    # position: 16 × 0.3 = 4.8
    expected = 4.0 + 1.6 + 4.8
    assert abs(out["raw_score"] - expected) < 1e-9


def test_compute_keyword_scores_normalizes_per_source():
    df = pd.DataFrame([
        {"title": "a", "source": "x", "rank": 1, "status": "SOAR", "rank_fluctuation": 8},
        {"title": "b", "source": "x", "rank": 20, "status": "DOWN", "rank_fluctuation": 1},
        {"title": "c", "source": "y", "rank": 1, "status": "NEW", "rank_fluctuation": 0},
    ])
    out = compute_keyword_scores(df, config=CONFIG)
    # source x 내에서 a > b
    a = out[(out["title"] == "a") & (out["source"] == "x")].iloc[0]
    b = out[(out["title"] == "b") & (out["source"] == "x")].iloc[0]
    assert a["normalized_score"] == 100.0
    assert b["normalized_score"] == 0.0
    # source y는 single row → 50.0 (max==min branch)
    c = out[out["source"] == "y"].iloc[0]
    assert c["normalized_score"] == 50.0


def test_abusive_soar_with_no_review_growth():
    row = pd.Series({"status": "SOAR", "rank_fluctuation": 8})
    assert is_abusive(row, review_growth=0.005, config=CONFIG) is True  # 0.5% 성장 < 2% threshold


def test_abusive_skipped_when_growth_unknown():
    row = pd.Series({"status": "SOAR", "rank_fluctuation": 8})
    assert is_abusive(row, review_growth=None, config=CONFIG) is False  # 데이터 부재 → 판정 안 함


def test_abusive_up_needs_min_fluctuation():
    row = pd.Series({"status": "UP", "rank_fluctuation": 2})
    # 변동 폭 2 < 임계값 5 → 검색 급등으로 안 봄
    assert is_abusive(row, review_growth=0.0, config=CONFIG) is False


def test_abusive_high_review_growth_clears_label():
    row = pd.Series({"status": "SOAR", "rank_fluctuation": 0})
    assert is_abusive(row, review_growth=0.10, config=CONFIG) is False  # 10% 성장 → 정상


def test_review_growth_lookup_first_day_is_none():
    rdf = pd.DataFrame([
        {"keyword": "k1", "collected_at": "2026-05-10T00:00:00Z", "total_reviews": 100},
    ])
    out = compute_review_growth_lookup(rdf, source="naver_smartstore", min_history_days=1)
    assert out[("k1", "naver_smartstore")] is None


def test_review_growth_lookup_two_days_computes():
    rdf = pd.DataFrame([
        {"keyword": "k1", "collected_at": "2026-05-09T00:00:00Z", "total_reviews": 100},
        {"keyword": "k1", "collected_at": "2026-05-10T00:00:00Z", "total_reviews": 110},
    ])
    out = compute_review_growth_lookup(rdf, source="naver_smartstore", min_history_days=1)
    assert abs(out[("k1", "naver_smartstore")] - 0.10) < 1e-9


def test_noise_label_below_threshold():
    df = pd.DataFrame([
        {"title": "high", "source": "x", "rank": 1, "status": "SOAR", "rank_fluctuation": 9},
        {"title": "low", "source": "x", "rank": 20, "status": "STAY", "rank_fluctuation": 0},
    ])
    out = compute_keyword_scores(df, config=CONFIG)
    assert out[out["title"] == "high"].iloc[0]["noise_label"] == False
    assert out[out["title"] == "low"].iloc[0]["noise_label"] == True
