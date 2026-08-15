import type {
  DashboardStats,
  Gift,
  GiftListResponse,
  CollectionRow,
  PricePoint,
} from "./types";

const BASE = "";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    cache: "no-store",
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!res.ok) throw new Error(`API ${res.status} ${res.statusText}`);
  return res.json();
}

export interface GiftListQuery {
  collection?: string;
  recommendation?: string;
  hide_skip?: boolean;
  beautiful_number?: boolean;
  min_score?: number;
  min_harmony?: number;
  min_price?: number;
  max_price?: number;
  max_rarity?: number;
  min_collection_floor?: number;
  max_collection_floor?: number;
  min_volume?: number;
  listed_within_minutes?: number;
  sort_by?:
    | "score" | "price_asc" | "price_desc" | "discount" | "harmony"
    | "volume" | "collection_floor" | "new" | "recent";
  page?: number;
  limit?: number;
}

export function listGifts(q: GiftListQuery = {}): Promise<GiftListResponse> {
  const params = new URLSearchParams();
  Object.entries(q).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") params.set(k, String(v));
  });
  return req<GiftListResponse>(`/api/gifts?${params.toString()}`);
}

export function getGift(giftId: string): Promise<Gift> {
  return req<Gift>(`/api/gifts/${encodeURIComponent(giftId)}`);
}

export function getGiftHistory(giftId: string): Promise<{ gift_id: string; points: PricePoint[] }> {
  return req(`/api/gifts/${encodeURIComponent(giftId)}/history`);
}

export function getStats(): Promise<DashboardStats> {
  return req<DashboardStats>("/api/analytics/stats");
}

export function getCollections(): Promise<{ items: CollectionRow[] }> {
  return req("/api/collections");
}

export function triggerCollection(): Promise<{ ok: boolean }> {
  return req("/api/collect/run", { method: "POST" });
}

export interface ScanStatus {
  enabled: boolean;
  interval_seconds: number;
  last_scan_new: number;
  last_scan_at: string | null;
  new_today: number;
}

export function getHealth(): Promise<{
  status: string;
  has_token: boolean;
  collect_interval_minutes: number;
  scan?: ScanStatus;
}> {
  return req("/api/health");
}
