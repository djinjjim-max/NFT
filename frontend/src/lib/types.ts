export type Recommendation = "BUY" | "WATCH" | "SKIP";

export interface GiftAnalysis {
  score_total: number;
  price_score: number;
  rarity_score: number;
  backdrop_score: number;
  symbol_score: number;
  number_score: number;
  visual_harmony_score: number | null;
  discount_percent: number;
  is_beautiful_number: boolean;
  recommendation: Recommendation;
  reasons: string[];
}

export interface Gift {
  gift_id: string;
  collection_name: string;
  title: string;
  number: number;
  image_url: string;
  model_name: string;
  model_rarity_per_mille: number | null;
  symbol_name: string;
  symbol_rarity_per_mille: number | null;
  symbol_image_url: string;
  backdrop_name: string;
  backdrop_rarity_per_mille: number | null;
  backdrop_center_color: string;
  backdrop_edge_color: string;
  backdrop_symbol_color: string;
  sale_price_ton: number;
  sale_price_nano: number;
  sales_count: number;
  is_on_sale: boolean;
  floor_price_ton: number;
  collection_floor_ton: number;
  collection_volume_ton: number;
  collection_prev_floor_ton: number;
  first_seen_at: string | null;
  updated_at: string | null;
  analysis: GiftAnalysis | null;
}

export interface GiftListResponse {
  items: Gift[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface DashboardStats {
  total_on_sale: number;
  collections_count: number;
  recommendations: { BUY: number; WATCH: number; SKIP: number };
  best_score: number;
  avg_discount_percent: number;
}

export interface CollectionRow {
  name: string;
  count: number;
}

export interface PricePoint {
  t: string;
  price_ton: number;
}
