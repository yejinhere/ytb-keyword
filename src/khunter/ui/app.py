import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from khunter.repositories.snapshot_repo import load_all, latest_run_meta

st.set_page_config(page_title="Keyword Hunter", page_icon="🎯", layout="wide")

st.title("🎯 YouTube 구매전환 키워드 헌터")
st.caption("중년 건강기능식품 · 다이어트식품 — 네이버 스마트스토어 베스트 + 데이터랩 쇼핑인사이트 (Phase 2)")

df = load_all()
meta = latest_run_meta()

# 상단 status 바 (UI-06)
top_cols = st.columns([2, 5])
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
            src_short = "snx" if c["source"] == "naver_smartstore" else "dlb"
            chips.append(f"{mark} {src_short}/{c['category_name'][:3]}/{c['age_type']}")
        st.markdown("**캠브 status:** " + "  ·  ".join(chips))

if df.empty:
    st.stop()

# 사이드바: 필터
st.sidebar.header("필터")

dates = sorted(df["collected_at"].str[:10].unique(), reverse=True)
selected_date = st.sidebar.selectbox("날짜", dates, index=0)

source_options = sorted(df["source"].unique())
source_label = {"naver_smartstore": "스마트스토어 베스트", "naver_datalab": "데이터랩 쇼핑인사이트"}
selected_sources = st.sidebar.multiselect(
    "소스",
    source_options,
    default=source_options,
    format_func=lambda s: source_label.get(s, s),
)

age_options = sorted(df["age_type"].unique())
selected_ages = st.sidebar.multiselect("연령", age_options, default=age_options)

cat_options = sorted(df["category_name"].unique())
selected_cats = st.sidebar.multiselect("카테고리", cat_options, default=cat_options)

# 같은 날짜 내 가장 최근 스냅샷
day_df = df[df["collected_at"].str.startswith(selected_date)]
latest_ts_for_day = day_df["collected_at"].max() if not day_df.empty else None
n_snapshots_today = day_df["collected_at"].nunique()

filt = (
    (df["collected_at"] == latest_ts_for_day)
    & df["source"].isin(selected_sources)
    & df["age_type"].isin(selected_ages)
    & df["category_name"].isin(selected_cats)
)
view = df.loc[filt].copy()

header_suffix = f" — 최근 스냅샷 {latest_ts_for_day}" if n_snapshots_today > 1 else ""
st.subheader(f"키워드 리스트 — {selected_date}  ({len(view)} rows){header_suffix}")
if n_snapshots_today > 1:
    st.caption(f"오늘 누적 스냅샷 {n_snapshots_today}개 중 가장 최근 것만 표시 (이전 스냅샷도 CSV에는 보존됨)")

view = view.sort_values(["source", "category_name", "age_type", "rank"]).reset_index(drop=True)

# 소스별 표시 (탭)
display_cols_full = [
    "source", "rank", "title", "status", "rank_fluctuation",
    "sub_category", "category_name", "age_type", "collector_status",
]
column_config = {
    "source": st.column_config.TextColumn("소스", width="small"),
    "rank": st.column_config.NumberColumn("순위", width="small"),
    "title": st.column_config.TextColumn("키워드", width="medium"),
    "status": st.column_config.TextColumn("상태", width="small", help="snxbest 전용 (UP/DOWN/NEW/SOAR)"),
    "rank_fluctuation": st.column_config.NumberColumn("변동", width="small"),
    "sub_category": st.column_config.TextColumn("세부 카테고리"),
    "category_name": st.column_config.TextColumn("대분류"),
    "age_type": st.column_config.TextColumn("연령"),
    "collector_status": st.column_config.TextColumn("수집상태", width="small"),
}

st.dataframe(
    view[display_cols_full],
    use_container_width=True,
    hide_index=True,
    column_config=column_config,
)

# CSV 내보내기 (UI-05)
export_cols = st.columns([1, 1, 4])
with export_cols[0]:
    st.download_button(
        "📥 현재 뷰 CSV",
        data=view.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"keywords_{selected_date}.csv",
        mime="text/csv",
        use_container_width=True,
    )
with export_cols[1]:
    st.download_button(
        "📥 전체 시계열 CSV",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="naver_daily_full.csv",
        mime="text/csv",
        use_container_width=True,
    )

with st.expander("ℹ️ 데이터 메타"):
    st.code(f"path: {ROOT / 'data' / 'processed' / 'naver_daily.csv'}")
    st.code(f"누적 행: {len(df)}  ·  누적 날짜: {df['collected_at'].str[:10].nunique()}  ·  소스: {sorted(df['source'].unique())}")
