import Dashboard from "@/components/Dashboard";
import { loadKeywords, loadReviews, latestRunMeta, reviewsToGrowthSource } from "@/lib/data";
import { scoreRows, computeReviewGrowthLookup } from "@/lib/scoring";

export const dynamic = "force-static";

export default async function Page() {
  const [keywords, reviews] = await Promise.all([loadKeywords(), loadReviews()]);
  const meta = latestRunMeta(keywords);
  const reviewGrowthLookup = computeReviewGrowthLookup(reviewsToGrowthSource(reviews));
  const trendLookup = new Map<string, number>(); // Phase 3 google_trends — 비어있음
  const scored = scoreRows(keywords, reviewGrowthLookup, trendLookup);

  const dates = Array.from(new Set(keywords.map((r) => r.collected_at.slice(0, 10)))).sort().reverse();

  return (
    <Dashboard
      rows={scored}
      cambos={meta.cambos}
      lastCollectedAt={meta.last_collected_at}
      dates={dates}
    />
  );
}
