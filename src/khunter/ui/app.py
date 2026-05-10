import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# src layout 처리
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from khunter.repositories.snapshot_repo import load_all, latest_run_meta

st.set_page_config(page_title="Keyword Hunter", page_icon="🎯", layout="wide")

st.title("🎯 YouTube 구매전환 키워드 헌터")
st.caption("중년 건강기능식품 · 다이어트식품 — 네이버 스마트스토어 베스트 시드 (Phase 1)")

df = load_all()
meta = latest_run_meta()

# 상단 status 바 (UI-06)
top_cols = st.columns([2, 3])
with top_cols[0]:
    if meta["last_collected_at"]:
        st.metric("마지막 갱신 (UTC)", meta["last_collected_at"])
    else:
        st.warning("아직 수집된 데이터가 없습니다. `uv run python scripts/collect_daily.py` 실행하세요.")
with top_cols[1]:
    if meta["cambos"]:
        chips = []
        for c in meta["cambos"]:
            mark = {"success": "✅", "partial": "⚠️", "failed": "❌"}.get(c["collector_status"], "·")
            chips.append(f"{mark} {c['category_name']}/{c['age_type']}")
        st.markdown("**캠브 status:** " + "  ".join(chips))

if df.empty:
    st.stop()

# 사이드바: 필터 (UI-01)
st.sidebar.header("필터")

dates = sorted(df["collected_at"].str[:10].unique(), reverse=True)
selected_date = st.sidebar.selectbox("날짜", dates, index=0)

age_options = sorted(df["age_type"].unique())
selected_ages = st.sidebar.multiselect("연령", age_options, default=age_options)

cat_options = sorted(df["category_name"].unique())
selected_cats = st.sidebar.multiselect("카테고리", cat_options, default=cat_options)

status_options = sorted(df["status"].dropna().unique().tolist())
selected_statuses = st.sidebar.multiselect("순위 상태 (UP/DOWN/NEW/SOAR)", status_options, default=status_options)

day_df = df[df["collected_at"].str.startswith(selected_date)]
# 같은 날짜에 여러 스냅샷이 있으면 가장 최근 collected_at만 표시
latest_ts_for_day = day_df["collected_at"].max() if not day_df.empty else None
filt = (
    (df["collected_at"] == latest_ts_for_day)
    & df["age_type"].isin(selected_ages)
    & df["category_name"].isin(selected_cats)
    & df["status"].isin(selected_statuses)
)
view = df.loc[filt].copy()

n_snapshots_today = day_df["collected_at"].nunique()
header_suffix = f" — 최근 스냅샷 {latest_ts_for_day}" if n_snapshots_today > 1 else ""
st.subheader(f"키워드 리스트 — {selected_date}  ({len(view)} rows){header_suffix}")
if n_snapshots_today > 1:
    st.caption(f"오늘 누적 스냅샷 {n_snapshots_today}개 중 가장 최근 것만 표시 (이전 스냅샷도 CSV에는 보존됨)")

# 정렬: rank ASC 기본, 사용자 컬럼 클릭으로 변경 가능
view = view.sort_values(["category_name", "age_type", "rank"]).reset_index(drop=True)

display_cols = [
    "rank", "title", "status", "rank_fluctuation",
    "sub_category", "category_name", "age_type", "collector_status",
]
st.dataframe(
    view[display_cols],
    use_container_width=True,
    hide_index=True,
    column_config={
        "rank": st.column_config.NumberColumn("순위", width="small"),
        "title": st.column_config.TextColumn("키워드", width="medium"),
        "status": st.column_config.TextColumn("상태", width="small"),
        "rank_fluctuation": st.column_config.NumberColumn("변동", width="small"),
        "sub_category": st.column_config.TextColumn("세부 카테고리"),
        "category_name": st.column_config.TextColumn("대분류"),
        "age_type": st.column_config.TextColumn("연령"),
        "collector_status": st.column_config.TextColumn("수집상태", width="small"),
    },
)

with st.expander("CSV 원본 미리보기"):
    st.code(f"path: {ROOT / 'data' / 'processed' / 'naver_daily.csv'}")
    st.code(f"누적 행: {len(df)}  ·  누적 날짜: {df['collected_at'].str[:10].nunique()}")
