"use client";

import { useMemo, useState } from "react";
import type { ScoreOutput, CamboStatus } from "@/lib/types";

type Props = {
  rows: ScoreOutput[];
  cambos: CamboStatus[];
  lastCollectedAt: string | null;
  dates: string[];
};

const SOURCE_LABEL: Record<string, string> = {
  naver_smartstore: "스마트스토어 베스트",
  naver_datalab: "데이터랩 쇼핑인사이트",
};

function statusMark(s: string): string {
  return s === "success" ? "✅" : s === "partial" ? "⚠️" : s === "failed" ? "❌" : "·";
}

export default function Dashboard({ rows, cambos, lastCollectedAt, dates }: Props) {
  const [date, setDate] = useState<string>(dates[0] ?? "");
  const sources = useMemo(() => Array.from(new Set(rows.map((r) => r.source))).sort(), [rows]);
  const ages = useMemo(() => Array.from(new Set(rows.map((r) => r.age_type))).sort(), [rows]);
  const cats = useMemo(() => Array.from(new Set(rows.map((r) => r.category_name))).sort(), [rows]);

  const [selSources, setSelSources] = useState<string[]>(sources);
  const [selAges, setSelAges] = useState<string[]>(ages);
  const [selCats, setSelCats] = useState<string[]>(cats);
  const [hideNoise, setHideNoise] = useState(false);
  const [excludeAbusive, setExcludeAbusive] = useState(false);
  const [topN, setTopN] = useState(10);

  // 같은 날짜 최근 스냅샷
  const dateRows = useMemo(() => rows.filter((r) => r.collected_at.startsWith(date)), [rows, date]);
  const latestTs = useMemo(() => dateRows.reduce((m, r) => (r.collected_at > m ? r.collected_at : m), ""), [dateRows]);
  const view = useMemo(() => {
    let v = dateRows.filter((r) => r.collected_at === latestTs)
      .filter((r) => selSources.includes(r.source))
      .filter((r) => selAges.includes(r.age_type))
      .filter((r) => selCats.includes(r.category_name));
    if (hideNoise) v = v.filter((r) => !r.noise_label);
    return v.slice().sort((a, b) => b.normalized_score - a.normalized_score);
  }, [dateRows, latestTs, selSources, selAges, selCats, hideNoise]);

  const topView = useMemo(() => {
    let v = view;
    if (excludeAbusive) v = v.filter((r) => !r.abusive_label);
    return v.slice(0, topN);
  }, [view, excludeAbusive, topN]);

  const abusiveCount = view.filter((r) => r.abusive_label).length;

  const toggle = (arr: string[], setArr: (v: string[]) => void, value: string) => {
    setArr(arr.includes(value) ? arr.filter((x) => x !== value) : [...arr, value]);
  };

  if (rows.length === 0) {
    return (
      <main className="max-w-6xl mx-auto p-8">
        <h1 className="text-2xl font-bold mb-2">🎯 YouTube 구매전환 키워드 헌터</h1>
        <p className="text-zinc-600 mb-6">중년 건강기능식품·다이어트식품</p>
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-6">
          <p className="font-semibold mb-2">📭 아직 수집된 데이터가 없습니다.</p>
          <p className="text-sm text-zinc-700">
            로컬에서 <code className="bg-zinc-200 px-1 rounded">uv run python scripts/collect_daily.py</code> 실행 후
            <code className="bg-zinc-200 px-1 rounded ml-1">public/data/</code>에 CSV를 커밋·푸시하세요.
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="max-w-7xl mx-auto p-6 space-y-4">
      <header className="flex items-baseline justify-between">
        <div>
          <h1 className="text-2xl font-bold">🎯 YouTube 구매전환 키워드 헌터</h1>
          <p className="text-sm text-zinc-500">중년 건강기능식품·다이어트식품 — 네이버 베스트 + 데이터랩</p>
        </div>
        <div className="text-right">
          <div className="text-xs text-zinc-500">마지막 갱신 (UTC)</div>
          <div className="font-mono text-sm">{lastCollectedAt}</div>
        </div>
      </header>

      <div className="text-xs text-zinc-600 flex flex-wrap gap-x-3 gap-y-1">
        {cambos.map((c) => (
          <span key={`${c.source}-${c.category_name}-${c.age_type}`} className="whitespace-nowrap">
            {statusMark(c.collector_status)} {c.source === "naver_smartstore" ? "snx" : "dlb"}/{c.category_name.slice(0, 3)}/{c.age_type}
          </span>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[220px_1fr] gap-4">
        <aside className="space-y-4 text-sm">
          <div>
            <label className="block text-xs text-zinc-500 mb-1">날짜</label>
            <select className="w-full border rounded px-2 py-1" value={date} onChange={(e) => setDate(e.target.value)}>
              {dates.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <div className="text-xs text-zinc-500 mb-1">소스</div>
            {sources.map((s) => (
              <label key={s} className="flex items-center gap-2 py-0.5">
                <input type="checkbox" checked={selSources.includes(s)} onChange={() => toggle(selSources, setSelSources, s)} />
                <span>{SOURCE_LABEL[s] ?? s}</span>
              </label>
            ))}
          </div>
          <div>
            <div className="text-xs text-zinc-500 mb-1">연령</div>
            {ages.map((a) => (
              <label key={a} className="flex items-center gap-2 py-0.5">
                <input type="checkbox" checked={selAges.includes(a)} onChange={() => toggle(selAges, setSelAges, a)} />
                <span>{a}</span>
              </label>
            ))}
          </div>
          <div>
            <div className="text-xs text-zinc-500 mb-1">카테고리</div>
            {cats.map((c) => (
              <label key={c} className="flex items-center gap-2 py-0.5">
                <input type="checkbox" checked={selCats.includes(c)} onChange={() => toggle(selCats, setSelCats, c)} />
                <span>{c}</span>
              </label>
            ))}
          </div>
          <div>
            <label className="flex items-center gap-2 py-0.5">
              <input type="checkbox" checked={hideNoise} onChange={(e) => setHideNoise(e.target.checked)} />
              <span className="text-zinc-700">노이즈 숨기기 (점수 &lt; 30)</span>
            </label>
          </div>
        </aside>

        <section className="space-y-6">
          <div className="border rounded-lg p-4">
            <div className="flex items-center justify-between mb-3 gap-3 flex-wrap">
              <h2 className="font-semibold">🏆 추천 TOP N</h2>
              <div className="flex items-center gap-3 text-sm">
                <label className="flex items-center gap-1">
                  N <input type="range" min={5} max={20} value={topN} onChange={(e) => setTopN(Number(e.target.value))} />
                  <span className="w-6 text-right">{topN}</span>
                </label>
                <label className="flex items-center gap-1">
                  <input type="checkbox" checked={excludeAbusive} onChange={(e) => setExcludeAbusive(e.target.checked)} />
                  의심 제외
                </label>
              </div>
            </div>
            {abusiveCount > 0 ? (
              <p className="text-xs text-amber-700 mb-2">⚠️ 인위 트래픽 의심 키워드 {abusiveCount}개 — 검색 급등 vs 리뷰 정체</p>
            ) : (
              <p className="text-xs text-zinc-500 mb-2">ℹ️ 비교용 이전 데이터 부재 (2일치 누적 후부터 어뷰징 라벨 판정)</p>
            )}
            <ScoreTable rows={topView} />
          </div>

          <div className="border rounded-lg p-4">
            <div className="flex items-baseline justify-between mb-3">
              <h2 className="font-semibold">키워드 리스트</h2>
              <span className="text-xs text-zinc-500">{view.length} rows · {latestTs}</span>
            </div>
            <ScoreTable rows={view} />
          </div>
        </section>
      </div>
    </main>
  );
}

function ScoreTable({ rows }: { rows: ScoreOutput[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="text-left text-zinc-500 border-b">
          <tr>
            <th className="py-2 pr-2 w-24">점수</th>
            <th className="py-2 pr-2 w-12">순위</th>
            <th className="py-2 pr-2">키워드</th>
            <th className="py-2 pr-2">상태</th>
            <th className="py-2 pr-2 w-12">변동</th>
            <th className="py-2 pr-2">세부</th>
            <th className="py-2 pr-2">대분류</th>
            <th className="py-2 pr-2">연령</th>
            <th className="py-2 pr-2">소스</th>
            <th className="py-2 pr-2 w-20">라벨</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={`${r.source}-${r.title}-${i}`} className="border-b border-zinc-100">
              <td className="py-1 pr-2">
                <div className="flex items-center gap-1">
                  <div className="w-12 bg-zinc-200 rounded h-1.5">
                    <div className="bg-rose-500 h-full rounded" style={{ width: `${Math.max(2, r.normalized_score)}%` }} />
                  </div>
                  <span className="text-xs tabular-nums w-6 text-right">{r.normalized_score.toFixed(0)}</span>
                </div>
              </td>
              <td className="py-1 pr-2 tabular-nums">{r.rank}</td>
              <td className="py-1 pr-2 font-medium">{r.title}</td>
              <td className="py-1 pr-2">
                {r.status && (
                  <span className={`px-1.5 py-0.5 rounded text-xs ${
                    r.status === "SOAR" ? "bg-rose-100 text-rose-700" :
                    r.status === "UP" ? "bg-emerald-100 text-emerald-700" :
                    r.status === "NEW" ? "bg-blue-100 text-blue-700" :
                    r.status === "DOWN" ? "bg-zinc-200 text-zinc-700" :
                    "bg-zinc-100 text-zinc-500"
                  }`}>{r.status}</span>
                )}
              </td>
              <td className="py-1 pr-2 tabular-nums">{r.rank_fluctuation || ""}</td>
              <td className="py-1 pr-2 text-zinc-600">{r.sub_category}</td>
              <td className="py-1 pr-2 text-zinc-600">{r.category_name}</td>
              <td className="py-1 pr-2 text-zinc-500 text-xs">{r.age_type}</td>
              <td className="py-1 pr-2 text-zinc-500 text-xs">{r.source === "naver_smartstore" ? "snx" : "dlb"}</td>
              <td className="py-1 pr-2">
                {r.abusive_label && <span className="text-xs px-1 rounded bg-amber-100 text-amber-700 mr-1">의심</span>}
                {r.noise_label && <span className="text-xs px-1 rounded bg-zinc-100 text-zinc-500">노이즈</span>}
              </td>
            </tr>
          ))}
          {rows.length === 0 && (
            <tr><td colSpan={10} className="py-4 text-center text-zinc-400">필터 결과 없음</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
