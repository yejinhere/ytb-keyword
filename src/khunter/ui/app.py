import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from khunter.repositories.snapshot_repo import load_all, latest_run_meta
from khunter.scoring import compute_keyword_scores, load_config, compute_review_growth_lookup
from khunter.collectors.snxbest_reviews import load_reviews

st.set_page_config(page_title="Keyword Hunter", page_icon="🎯", layout="wide")

st.title("🎯 YouTube 구매전환 키워드 헌터")
st.caption("중년 건강기능식품 · 다이어트식품 — 네이버 베스트 + 데이터랩 + 점수 (Phase 3)")

df = load_all()
meta = latest_run_meta()
config = load_config()
reviews_df = load_reviews()

# 트렌드 CSV 로드 (없으면 빈 DataFrame)
trends_path = ROOT / "data" / "processed" / "trends_daily.csv"
trends_df = (
    pd.read_csv(trends_path, parse_dates=["bucket_date"], encoding="utf-8")
    if trends_path.exists() else pd.DataFrame(columns=["collected_at", "keyword", "bucket_date", "value"])
)

# 상단 status 바
top_cols = st.columns([2, 5])
with top_cols[0]:
    if meta["last_collected_at"]:
        st.metric("마지막 갱신 (UTC)", meta["last_collected_at"])
    else:
        st.info(
            "📭 아직 수집된 데이터가 없습니다.\n\n"
            "**로컬 사용:** `uv run python scripts/collect_daily.py`\n\n"
            "**배포 사이트라면:** 데이터는 본인 맥북에서 수집·커밋한 후 배포에 반영됩니다."
        )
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
    "소스", source_options, default=source_options,
    format_func=lambda s: source_label.get(s, s),
)
age_options = sorted(df["age_type"].unique())
selected_ages = st.sidebar.multiselect("연령", age_options, default=age_options)
cat_options = sorted(df["category_name"].unique())
selected_cats = st.sidebar.multiselect("카테고리", cat_options, default=cat_options)

st.sidebar.divider()
st.sidebar.subheader("스코어")
hide_noise = st.sidebar.checkbox("노이즈 라벨 숨기기 (정규화점수 < {:.0f})".format(config.noise_avg_score), value=False)

# 같은 날짜 최근 스냅샷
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

# 스코어링 (Google Trends 4w rate lookup — 있으면 사용)
trends_lookup: dict[str, float] = {}
if not trends_df.empty:
    # 가장 최근 trend 호출 결과의 키워드별 4주 상승률은 각 keyword의 마지막 7일 평균 vs 직전 21일 평균
    for kw, grp in trends_df.groupby("keyword"):
        latest_run = grp[grp["collected_at"] == grp["collected_at"].max()].sort_values("bucket_date")
        if len(latest_run) >= 8:
            recent = latest_run["value"].tail(7).mean()
            older_slice = latest_run["value"].iloc[:-7]
            if not older_slice.empty and older_slice.mean() > 0:
                trends_lookup[kw] = float((recent - older_slice.mean()) / older_slice.mean() * 100)

review_growth_lookup = compute_review_growth_lookup(
    reviews_df, source="naver_smartstore",
    min_history_days=config.abusive.get("min_history_days", 1),
)
# datalab도 동일 키워드로 lookup 공유
review_growth_lookup_dl = {(k, "naver_datalab"): v for (k, _), v in review_growth_lookup.items()}
review_growth_lookup.update(review_growth_lookup_dl)

scores = compute_keyword_scores(view, config=config, trends_lookup=trends_lookup,
                                review_growth_lookup=review_growth_lookup)
view = view.merge(
    scores[["title", "source", "raw_score", "normalized_score", "noise_label",
            "abusive_label", "review_growth"]],
    on=["title", "source"], how="left",
)

if hide_noise:
    view = view[~view["noise_label"].fillna(False)]

view = view.sort_values(["normalized_score"], ascending=False).reset_index(drop=True)

# UI-07: 이번 주 추천 TOP N (스코어 상위)
st.subheader("🏆 추천 TOP N — 콘텐츠 후보")
topn_cols = st.columns([1, 1, 4])
with topn_cols[0]:
    n_top = st.slider("N", min_value=5, max_value=20, value=10, step=1)
with topn_cols[1]:
    exclude_abusive = st.checkbox("의심 트래픽 제외", value=False, help="UI-08: 라벨만, 자동필터는 사용자 선택")
top_view = view.copy()
if exclude_abusive:
    top_view = top_view[~top_view["abusive_label"].fillna(False)]
top_view = top_view.head(n_top)

abusive_count = int(view["abusive_label"].fillna(False).sum())
if abusive_count > 0:
    st.caption(f"⚠️ 인위 트래픽 의심 키워드 {abusive_count}개 — 검색 급등 대비 리뷰 정체 패턴")
elif reviews_df.empty:
    st.caption("ℹ️ 리뷰 데이터 누적 중. 2일치 누적 후부터 어뷰징 라벨 판정 가능.")
else:
    st.caption("✅ 의심 트래픽 패턴 없음 (또는 비교용 이전 데이터 부재)")

display_top = ["normalized_score", "rank", "title", "source", "status", "rank_fluctuation",
               "review_growth", "noise_label", "abusive_label", "category_name", "age_type"]
top_column_config = {
    "normalized_score": st.column_config.ProgressColumn("점수", min_value=0, max_value=100, format="%.0f"),
    "rank": st.column_config.NumberColumn("순위", width="small"),
    "title": st.column_config.TextColumn("키워드", width="medium"),
    "source": st.column_config.TextColumn("소스", width="small"),
    "status": st.column_config.TextColumn("상태", width="small"),
    "rank_fluctuation": st.column_config.NumberColumn("변동", width="small"),
    "review_growth": st.column_config.NumberColumn("리뷰성장", format="%.2f", help="(today-prev)/prev. 빈 값 = 데이터 부재"),
    "noise_label": st.column_config.CheckboxColumn("노이즈?", width="small"),
    "abusive_label": st.column_config.CheckboxColumn("의심?", width="small", help="검색 급등 + 리뷰 정체"),
    "category_name": st.column_config.TextColumn("대분류"),
    "age_type": st.column_config.TextColumn("연령"),
}
st.dataframe(top_view[display_top], hide_index=True, use_container_width=True, column_config=top_column_config)
st.markdown("---")

header_suffix = f" — 최근 스냅샷 {latest_ts_for_day}" if n_snapshots_today > 1 else ""
st.subheader(f"키워드 리스트 — {selected_date}  ({len(view)} rows){header_suffix}")
if n_snapshots_today > 1:
    st.caption(f"오늘 누적 스냅샷 {n_snapshots_today}개 중 가장 최근 것만 표시")

display_cols = [
    "normalized_score", "source", "rank", "title", "status", "rank_fluctuation",
    "review_growth", "sub_category", "category_name", "age_type",
    "noise_label", "abusive_label",
]
column_config = {
    "normalized_score": st.column_config.ProgressColumn("점수", min_value=0, max_value=100, format="%.0f"),
    "source": st.column_config.TextColumn("소스", width="small"),
    "rank": st.column_config.NumberColumn("순위", width="small"),
    "title": st.column_config.TextColumn("키워드", width="medium"),
    "status": st.column_config.TextColumn("상태", width="small"),
    "rank_fluctuation": st.column_config.NumberColumn("변동", width="small"),
    "sub_category": st.column_config.TextColumn("세부 카테고리"),
    "category_name": st.column_config.TextColumn("대분류"),
    "age_type": st.column_config.TextColumn("연령"),
    "review_growth": st.column_config.NumberColumn("리뷰성장", format="%.2f"),
    "noise_label": st.column_config.CheckboxColumn("노이즈?", width="small"),
    "abusive_label": st.column_config.CheckboxColumn("의심?", width="small"),
}

selection = st.dataframe(
    view[display_cols],
    use_container_width=True,
    hide_index=True,
    column_config=column_config,
    on_select="rerun",
    selection_mode="single-row",
)

# 상세: 선택된 키워드의 12주 차트 (UI-02)
selected_rows = selection.selection.rows if hasattr(selection, "selection") else []
if selected_rows:
    sel_idx = selected_rows[0]
    sel_kw = view.iloc[sel_idx]["title"]
    sel_source = view.iloc[sel_idx]["source"]
    st.markdown("---")
    st.subheader(f"📊 상세: **{sel_kw}** ({source_label.get(sel_source, sel_source)})")

    chart_cols = st.columns([3, 2])

    with chart_cols[0]:
        # Google Trends 12주 라인
        gt = trends_df[trends_df["keyword"] == sel_kw]
        if not gt.empty:
            latest_run = gt[gt["collected_at"] == gt["collected_at"].max()].sort_values("bucket_date")
            fig = px.line(latest_run, x="bucket_date", y="value",
                          title=f"Google Trends 관심도 (12주, KR)", markers=True)
            fig.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig, use_container_width=True)
        else:
            # fallback: 내부 rank 시계열
            internal = df[(df["title"] == sel_kw) & (df["source"] == sel_source)].sort_values("collected_at")
            if len(internal) >= 2:
                internal["day"] = internal["collected_at"].str[:10]
                daily = internal.groupby("day", as_index=False)["rank"].min()  # 같은 날 여러 스냅샷 → 최저 순위
                fig = px.line(daily, x="day", y="rank", markers=True,
                              title="내부 순위 추세 (Google Trends 미수집 — 내부 시계열)")
                fig.update_yaxes(autorange="reversed")  # 1위가 위로
                fig.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("아직 시계열 데이터가 부족합니다. Google Trends가 수집되거나 며칠 누적 후 차트가 나타납니다.")

    with chart_cols[1]:
        st.markdown("**점수 분해**")
        score_row = scores[(scores["title"] == sel_kw) & (scores["source"] == sel_source)]
        if not score_row.empty:
            r = score_row.iloc[0]
            comp = pd.DataFrame({
                "컴포넌트": ["status_score", "fluctuation_score", "position_score", "google_trends_4w"],
                "값": [r["status_score"], r["fluctuation_score"], r["position_score"], r["google_trends_4w"]],
            })
            st.dataframe(comp, hide_index=True, use_container_width=True)
            st.metric("raw_score", f"{r['raw_score']:.2f}")
            st.metric("normalized_score", f"{r['normalized_score']:.0f}/100")

# CSV 내보내기
export_cols = st.columns([1, 1, 4])
with export_cols[0]:
    st.download_button("📥 현재 뷰 CSV", data=view.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"keywords_{selected_date}.csv", mime="text/csv", use_container_width=True)
with export_cols[1]:
    st.download_button("📥 전체 시계열 CSV", data=df.to_csv(index=False).encode("utf-8-sig"),
                       file_name="naver_daily_full.csv", mime="text/csv", use_container_width=True)

with st.expander("ℹ️ 데이터/스코어 메타"):
    st.code(f"누적 행: {len(df)}  ·  날짜: {df['collected_at'].str[:10].nunique()}  ·  소스: {sorted(df['source'].unique())}")
    st.code(f"trends rows: {len(trends_df)}  ·  trends keywords: {trends_df['keyword'].nunique() if not trends_df.empty else 0}")
    st.code(f"weights: {config.weights}")
    st.code(f"seasonality enabled: {config.seasonality_enabled} (SCORE-06)")
    st.code(f"accel min weeks: {config.accel_min_weeks} (SCORE-02)")
