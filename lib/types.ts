export type KeywordRow = {
  collected_at: string;
  source: string;
  age_type: string;
  category_id: string;
  category_name: string;
  rank: number;
  title: string;
  status: string;
  rank_fluctuation: number;
  rank_id: string;
  sub_category: string;
  collector_status: string;
};

export type ReviewRow = {
  collected_at: string;
  cambo_id: string;
  category_id: string;
  age_type: string;
  rank_id: string;
  keyword: string;
  total_reviews: number;
  n_products: number;
  top_review_score: number;
};

export type ScoreOutput = KeywordRow & {
  raw_score: number;
  normalized_score: number;
  status_score: number;
  fluctuation_score: number;
  position_score: number;
  google_trends_4w: number;
  review_growth_score: number;
  review_growth: number | null;
  noise_label: boolean;
  abusive_label: boolean;
};

export type CamboStatus = {
  source: string;
  category_name: string;
  age_type: string;
  collector_status: string;
  collected_at: string;
};
