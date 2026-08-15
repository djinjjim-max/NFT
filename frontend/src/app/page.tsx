"use client";

import { useEffect, useMemo, useState } from "react";
import { Header } from "@/components/Header";
import { StatsCards } from "@/components/StatsCards";
import { Filters, DEFAULT_FILTERS, type FilterState } from "@/components/Filters";
import { GiftGrid } from "@/components/GiftGrid";
import { getStats, listGifts, getCollections } from "@/lib/api";
import type { CollectionRow, DashboardStats, Gift } from "@/lib/types";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [collections, setCollections] = useState<CollectionRow[]>([]);
  const [gifts, setGifts] = useState<Gift[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS);
  const [error, setError] = useState<string | null>(null);

  // Persist filters across reloads (localStorage). Load once on mount;
  // merge with defaults so newly-added filter fields don't break old saves.
  useEffect(() => {
    try {
      const saved = localStorage.getItem("mrkt.filters");
      if (saved) setFilters({ ...DEFAULT_FILTERS, ...JSON.parse(saved) });
    } catch {
      /* ignore corrupt storage */
    }
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem("mrkt.filters", JSON.stringify(filters));
    } catch {
      /* storage full/unavailable */
    }
  }, [filters]);

  const query = useMemo(() => {
    const q: Record<string, string | number | boolean> = { limit: 120 };
    if (filters.collection) q.collection = filters.collection;
    if (filters.recommendation) q.recommendation = filters.recommendation;
    if (filters.hide_skip) q.hide_skip = true;
    if (filters.beautiful_number) q.beautiful_number = true;
    if (filters.min_score) q.min_score = Number(filters.min_score);
    if (filters.min_harmony) q.min_harmony = Number(filters.min_harmony);
    if (filters.min_price) q.min_price = Number(filters.min_price);
    if (filters.max_price) q.max_price = Number(filters.max_price);
    if (filters.min_collection_floor) q.min_collection_floor = Number(filters.min_collection_floor);
    if (filters.max_collection_floor) q.max_collection_floor = Number(filters.max_collection_floor);
    if (filters.min_volume) q.min_volume = Number(filters.min_volume);
    if (filters.sort_by) q.sort_by = filters.sort_by;
    return q;
  }, [filters]);

  useEffect(() => {
    getStats().then(setStats).catch(() => setStats(null));
    getCollections()
      .then((r) => setCollections(r.items))
      .catch(() => setCollections([]));
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    listGifts(query as never)
      .then((r) => {
        if (!cancelled) {
          setGifts(r.items);
          setTotal(r.total);
        }
      })
      .catch((e) => {
        if (!cancelled) setError(String(e.message || e));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [query]);

  return (
    <>
      <Header />
      <main className="mx-auto max-w-[1600px] px-6 py-8">
        <div className="mb-8">
          <h1 className="text-2xl font-bold tracking-tight md:text-3xl">
            Аналитический радар{" "}
            <span className="bg-gradient-to-r from-cyan-400 to-buy bg-clip-text text-transparent">
              MRKT
            </span>
          </h1>
          <p className="mt-1 text-sm text-text-secondary">
            Ищем недооценённые NFT-подарки Telegram — редкая модель, хороший фон, цена ниже
            floor. Никакой автопокупки, только сигналы для ручного решения.
          </p>
        </div>

        <div className="mb-6">
          <StatsCards stats={stats} />
        </div>

        <div className="mb-4">
          <Filters value={filters} onChange={setFilters} collections={collections} />
        </div>

        {error && (
          <div className="panel mb-4 border-red-500/30 bg-red-500/5 px-4 py-3 text-sm text-red-300">
            Не удалось загрузить данные: {error}. Проверь, что бэкенд запущен на порту 8000.
          </div>
        )}

        <GiftGrid gifts={gifts} loading={loading} total={total} />

        <footer className="mt-10 border-t border-line pt-6 text-center text-xs text-text-muted">
          <span className="mono">MRKT Analyzer v0.1</span> · только аналитика, не финансовый
          совет · данные{" "}
          <a
            className="link-underline text-cyan-400"
            href="https://tgmrkt.io"
            target="_blank"
            rel="noopener noreferrer"
          >
            tgmrkt.io
          </a>
        </footer>
      </main>
    </>
  );
}
