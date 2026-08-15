"use client";

import Link from "next/link";
import { use, useEffect, useState } from "react";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { Header } from "@/components/Header";
import { RecoBadge, ScorePill } from "@/components/ScoreBadge";
import { PriceChart } from "@/components/PriceChart";
import { GiftBackdrop } from "@/components/GiftBackdrop";
import { getGift } from "@/lib/api";
import type { Gift } from "@/lib/types";

function ScoreBar({
  label,
  value,
  max,
  color,
}: {
  label: string;
  value: number;
  max: number;
  color: string;
}) {
  const pct = Math.min(100, Math.max(0, (value / max) * 100));
  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between text-xs">
        <span className="text-text-secondary">{label}</span>
        <span className="mono text-text-primary">
          {value.toFixed(0)} <span className="text-text-muted">/ {max}</span>
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-white/5">
        <div
          className="h-full transition-all"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  );
}

function Prop({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="panel p-4">
      <div className="text-[10px] uppercase tracking-widest text-text-muted">{label}</div>
      <div className="mt-1 text-lg font-semibold text-text-primary">{value}</div>
      {hint && <div className="mt-0.5 text-xs text-text-muted">{hint}</div>}
    </div>
  );
}

export default function GiftDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [gift, setGift] = useState<Gift | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getGift(id).then(setGift).catch((e) => setError(String(e.message || e)));
  }, [id]);

  const mrktUrl = `https://t.me/mrkt/app?startapp=gift_${id}`;

  if (error) {
    return (
      <>
        <Header />
        <main className="mx-auto max-w-4xl px-6 py-16 text-center">
          <div className="text-lg text-text-muted mb-4">Подарок не найден</div>
          <Link href="/" className="text-cyan-400 link-underline">
            ← На дашборд
          </Link>
        </main>
      </>
    );
  }

  if (!gift) {
    return (
      <>
        <Header />
        <main className="mx-auto max-w-6xl px-6 py-8 space-y-4">
          <div className="panel h-32 animate-pulse" />
          <div className="panel h-64 animate-pulse" />
        </main>
      </>
    );
  }

  const a = gift.analysis;

  return (
    <>
      <Header />
      <main className="mx-auto max-w-6xl px-6 py-8">
        <Link
          href="/"
          className="mb-6 inline-flex items-center gap-1 text-sm text-text-secondary hover:text-cyan-400 transition"
        >
          <ArrowLeft className="h-4 w-4" />
          На дашборд
        </Link>

        {/* Hero */}
        <div className="panel p-6 mb-6 relative overflow-hidden">
          <div className="absolute -top-24 -right-24 h-64 w-64 rounded-full bg-gradient-to-br from-cyan-400/20 to-buy/10 blur-3xl" />
          <div className="relative flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
            <div className="flex items-start gap-4">
              {gift.image_url && (
                <GiftBackdrop
                  gift={gift}
                  cell={20}
                  className="hidden h-24 w-24 shrink-0 rounded-xl border border-line-hi sm:block"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={gift.image_url}
                    alt={gift.model_name}
                    className="h-full w-full object-contain"
                  />
                </GiftBackdrop>
              )}
              <div>
              <div className="text-sm text-text-muted">{gift.collection_name}</div>
              <h1 className="mt-1 text-3xl font-bold tracking-tight">
                {gift.model_name || gift.title}{" "}
                <span className="mono text-text-muted">#{gift.number}</span>
              </h1>
              <div className="mt-4 flex flex-wrap items-center gap-3">
                {a && <RecoBadge reco={a.recommendation} pulse />}
                {a && <ScorePill score={a.score_total} />}
                {a && a.discount_percent > 0 && (
                  <span className="chip text-buy border-buy/30 bg-buy/5">
                    −{a.discount_percent.toFixed(0)}% от floor
                  </span>
                )}
              </div>
              </div>
            </div>
            <div className="flex flex-col items-start gap-2 md:items-end">
              <div className="mono text-3xl font-bold text-text-primary tabular-nums">
                {gift.sale_price_ton.toFixed(2)}{" "}
                <span className="text-sm text-text-muted">TON</span>
              </div>
              {gift.floor_price_ton > 0 && (
                <div className="text-xs text-text-muted mono">
                  floor {gift.floor_price_ton.toFixed(2)} TON
                </div>
              )}
              <a
                href={mrktUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-2 inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-cyan-400 to-buy px-4 py-2 text-sm font-bold text-black shadow-glow hover:opacity-90 transition"
              >
                <ExternalLink className="h-4 w-4" />
                Купить на MRKT
              </a>
            </div>
          </div>
        </div>

        {/* Grid */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Score breakdown */}
          <div className="lg:col-span-2 space-y-6">
            {a && (
              <div className="panel p-5">
                <div className="mb-4 text-sm font-semibold">Разбор рейтинга</div>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <ScoreBar label="Цена vs floor" value={a.price_score} max={40} color="#00ffa3" />
                  <ScoreBar label="Редкость модели" value={a.rarity_score} max={25} color="#00d4ff" />
                  <ScoreBar label="Редкость фона" value={a.backdrop_score} max={15} color="#ffb800" />
                  <ScoreBar label="Символ" value={a.symbol_score} max={10} color="#ff5eaa" />
                  <ScoreBar label="Номер NFT" value={a.number_score} max={10} color="#a78bfa" />
                  {a.visual_harmony_score !== null && (
                    <ScoreBar
                      label="Визуальная гармония"
                      value={a.visual_harmony_score}
                      max={10}
                      color="#6ee7b7"
                    />
                  )}
                </div>

                {a.reasons.length > 0 && (
                  <div className="mt-6 border-t border-line pt-4">
                    <div className="mb-2 text-[10px] uppercase tracking-widest text-text-muted">
                      Почему это интересно
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {a.reasons.map((r, i) => (
                        <span
                          key={i}
                          className="chip border-buy/20 bg-buy/5 text-text-primary"
                        >
                          {r}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            <PriceChart giftId={gift.gift_id} />
          </div>

          {/* Props */}
          <div className="space-y-4">
            <Prop
              label="Модель"
              value={gift.model_name || "—"}
              hint={
                gift.model_rarity_per_mille !== null
                  ? `rarity ${gift.model_rarity_per_mille}‰`
                  : undefined
              }
            />
            <Prop
              label="Фон"
              value={gift.backdrop_name || "—"}
              hint={
                gift.backdrop_rarity_per_mille !== null
                  ? `rarity ${gift.backdrop_rarity_per_mille}‰`
                  : undefined
              }
            />
            <Prop
              label="Символ"
              value={gift.symbol_name || "—"}
              hint={
                gift.symbol_rarity_per_mille !== null
                  ? `rarity ${gift.symbol_rarity_per_mille}‰`
                  : undefined
              }
            />
            <Prop
              label="Номер"
              value={`#${gift.number}`}
              hint={a?.is_beautiful_number ? "🔢 красивый номер" : undefined}
            />
            <Prop label="Продаж" value={gift.sales_count.toString()} />
            {gift.collection_floor_ton > 0 && (
              <Prop
                label="Флор коллекции"
                value={`${gift.collection_floor_ton.toFixed(2)} TON`}
                hint={
                  gift.collection_prev_floor_ton > 0
                    ? `вчера ${gift.collection_prev_floor_ton.toFixed(2)} TON`
                    : undefined
                }
              />
            )}
            {gift.collection_volume_ton > 0 && (
              <Prop
                label="Объём коллекции (24ч)"
                value={`${gift.collection_volume_ton.toFixed(0)} TON`}
              />
            )}
          </div>
        </div>
      </main>
    </>
  );
}
