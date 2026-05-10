import type { KeywordRow, ScoreOutput } from "./types";

// config/weights.yaml 미러 (build-time 동기화 — yaml 파싱 의존성 없이 hardcode)
export const WEIGHTS = {
  status_signal: 1.0,
  rank_fluctuation: 0.4,
  rank_position: 0.3,
  google_trends_4w: 0.0,
  review_growth: 0.5,
};

const STATUS_SCORE_MAP: Record<string, number> = {
  UP: 1.0, DOWN: -1.0, NEW: 2.0, SOAR: 3.0, STAY: 0.0, SAME: 0.0,
};

const NOISE_THRESHOLD = 30;

const ABUSIVE = {
  enabled: true,
  status_in: ["SOAR", "UP"],
  rank_fluctuation_min: 5,
  review_growth_max: 0.02,
};

export function statusScore(status: string | null | undefined, fluct: number): number {
  if (!status) return 0;
  const base = STATUS_SCORE_MAP[status] ?? 0;
  if (status === "UP" || status === "DOWN") return base * Math.abs(fluct || 0);
  return base;
}

export function positionScore(rank: number): number {
  if (!rank || rank < 1 || rank > 20) return 0;
  return 21 - rank;
}

export function isAbusive(row: KeywordRow, reviewGrowth: number | null): boolean {
  if (!ABUSIVE.enabled || reviewGrowth == null) return false;
  if (!ABUSIVE.status_in.includes(row.status)) return false;
  if (row.status === "UP" && Math.abs(row.rank_fluctuation || 0) < ABUSIVE.rank_fluctuation_min) return false;
  if (reviewGrowth >= ABUSIVE.review_growth_max) return false;
  return true;
}

export function scoreRows(
  rows: KeywordRow[],
  reviewGrowthLookup: Map<string, number | null>,
  trendLookup: Map<string, number>
): ScoreOutput[] {
  const scored = rows.map((row) => {
    const rg = reviewGrowthLookup.get(`${row.title}::${row.source}`) ?? null;
    const t4 = trendLookup.get(row.title) ?? 0;
    const ss = statusScore(row.status, row.rank_fluctuation) * WEIGHTS.status_signal;
    const fluctAbs = Math.abs(row.rank_fluctuation || 0);
    const fs = (row.status === "UP" || row.status === "DOWN" ? fluctAbs : 0) * WEIGHTS.rank_fluctuation;
    const ps = positionScore(row.rank) * WEIGHTS.rank_position;
    const gt = t4 * WEIGHTS.google_trends_4w;
    const rgScore = Math.max(0, rg ?? 0) * 100 * WEIGHTS.review_growth;
    const raw = ss + fs + ps + gt + rgScore;
    return {
      ...row,
      raw_score: raw,
      status_score: ss,
      fluctuation_score: fs,
      position_score: ps,
      google_trends_4w: gt,
      review_growth_score: rgScore,
      review_growth: rg,
      normalized_score: 0,
      noise_label: false,
      abusive_label: isAbusive(row, rg),
    } as ScoreOutput;
  });
  // source 단위 정규화
  const bySource = new Map<string, ScoreOutput[]>();
  for (const r of scored) {
    if (!bySource.has(r.source)) bySource.set(r.source, []);
    bySource.get(r.source)!.push(r);
  }
  for (const group of bySource.values()) {
    const max = Math.max(...group.map((r) => r.raw_score));
    const min = Math.min(...group.map((r) => r.raw_score));
    for (const r of group) {
      r.normalized_score = max === min ? 50 : (100 * (r.raw_score - min)) / (max - min);
      r.noise_label = r.normalized_score < NOISE_THRESHOLD;
    }
  }
  return scored;
}

export function computeReviewGrowthLookup(reviewsByKeywordDate: Map<string, Map<string, number>>): Map<string, number | null> {
  // key: "keyword" → Map<date, total_reviews>
  // returns Map<"keyword::source", growth | null> for both sources
  const out = new Map<string, number | null>();
  for (const [kw, byDate] of reviewsByKeywordDate.entries()) {
    const dates = [...byDate.keys()].sort();
    if (dates.length < 2) {
      out.set(`${kw}::naver_smartstore`, null);
      out.set(`${kw}::naver_datalab`, null);
      continue;
    }
    const today = byDate.get(dates[dates.length - 1]) ?? 0;
    const prev = byDate.get(dates[dates.length - 2]) ?? 0;
    const growth = prev > 0 ? (today - prev) / prev : null;
    out.set(`${kw}::naver_smartstore`, growth);
    out.set(`${kw}::naver_datalab`, growth);
  }
  return out;
}
