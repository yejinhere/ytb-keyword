import { promises as fs } from "fs";
import path from "path";
import Papa from "papaparse";
import type { KeywordRow, ReviewRow, CamboStatus } from "./types";

const DATA_ROOT = path.join(process.cwd(), "public", "data");

async function readCsv<T>(filename: string): Promise<T[]> {
  try {
    const text = await fs.readFile(path.join(DATA_ROOT, filename), "utf-8");
    const parsed = Papa.parse<T>(text, { header: true, dynamicTyping: false, skipEmptyLines: true });
    return parsed.data as T[];
  } catch {
    return [];
  }
}

export async function loadKeywords(): Promise<KeywordRow[]> {
  const rows = await readCsv<KeywordRow>("naver_daily.csv");
  return rows.map((r) => ({
    ...r,
    rank: Number(r.rank ?? 0),
    rank_fluctuation: Number(r.rank_fluctuation ?? 0),
    category_id: String(r.category_id ?? ""),
    rank_id: String(r.rank_id ?? ""),
    status: String(r.status ?? ""),
    title: String(r.title ?? ""),
  }));
}

export async function loadReviews(): Promise<ReviewRow[]> {
  const rows = await readCsv<ReviewRow>("reviews_daily.csv");
  return rows.map((r) => ({
    ...r,
    total_reviews: Number(r.total_reviews ?? 0),
    n_products: Number(r.n_products ?? 0),
    top_review_score: Number(r.top_review_score ?? 0),
    rank_id: String(r.rank_id ?? ""),
    category_id: String(r.category_id ?? ""),
  }));
}

export function latestRunMeta(rows: KeywordRow[]): { last_collected_at: string | null; cambos: CamboStatus[] } {
  if (rows.length === 0) return { last_collected_at: null, cambos: [] };
  // (source, category, age) 별 최신 collected_at
  const groupKey = (r: KeywordRow) => `${r.source}::${r.category_name}::${r.age_type}`;
  const latest = new Map<string, KeywordRow>();
  for (const r of rows) {
    const k = groupKey(r);
    const existing = latest.get(k);
    if (!existing || r.collected_at > existing.collected_at) latest.set(k, r);
  }
  const cambos = [...latest.values()].map((r) => ({
    source: r.source,
    category_name: r.category_name,
    age_type: r.age_type,
    collector_status: r.collector_status,
    collected_at: r.collected_at,
  }));
  cambos.sort((a, b) => (a.source + a.category_name + a.age_type).localeCompare(b.source + b.category_name + b.age_type));
  const last = rows.reduce((m, r) => (r.collected_at > m ? r.collected_at : m), "");
  return { last_collected_at: last, cambos };
}

export function reviewsToGrowthSource(reviews: ReviewRow[]): Map<string, Map<string, number>> {
  // keyword → Map<YYYY-MM-DD, totalReviews summed across cambos>
  const out = new Map<string, Map<string, number>>();
  for (const r of reviews) {
    const date = (r.collected_at || "").slice(0, 10);
    if (!date || !r.keyword) continue;
    if (!out.has(r.keyword)) out.set(r.keyword, new Map());
    const inner = out.get(r.keyword)!;
    inner.set(date, (inner.get(date) ?? 0) + Number(r.total_reviews ?? 0));
  }
  return out;
}
