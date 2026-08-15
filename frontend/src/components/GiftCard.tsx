"use client";

import Link from "next/link";
import { useState } from "react";
import { ExternalLink } from "lucide-react";
import type { Gift } from "@/lib/types";
import { RecoBadge } from "./ScoreBadge";
import { GiftBackdrop } from "./GiftBackdrop";

function mrktUrl(gift: Gift): string {
  return `https://t.me/mrkt/app?startapp=gift_${gift.gift_id}`;
}

function GiftImage({ gift }: { gift: Gift }) {
  const [err, setErr] = useState(false);
  if (!gift.image_url || err) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-white/[0.02] text-4xl">
        🎁
      </div>
    );
  }
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={gift.image_url}
      alt={gift.model_name || gift.collection_name}
      loading="lazy"
      onError={() => setErr(true)}
      className="h-full w-full object-contain transition duration-300 group-hover:scale-105"
    />
  );
}

function isFresh(iso: string | null, minutes = 15): boolean {
  if (!iso) return false;
  const t = new Date(iso).getTime();
  return Number.isFinite(t) && Date.now() - t < minutes * 60_000;
}

export function GiftCard({ gift }: { gift: Gift }) {
  const a = gift.analysis;
  const reco = a?.recommendation ?? "SKIP";
  const fresh = isFresh(gift.first_seen_at);
  const scoreColor =
    (a?.score_total ?? 0) >= 42 ? "text-buy" : (a?.score_total ?? 0) >= 32 ? "text-watch" : "text-text-secondary";

  return (
    <div
      className={`panel group relative flex flex-col overflow-hidden transition duration-200 hover:-translate-y-0.5 hover:bg-bg-panelHi ${
        reco === "BUY" ? "ring-1 ring-buy/30" : ""
      }`}
    >
      {/* Image + overlays */}
      <Link href={`/gift/${gift.gift_id}`} className="relative block">
        <GiftBackdrop gift={gift} cell={26} className="aspect-square w-full">
          <GiftImage gift={gift} />
        </GiftBackdrop>

        {/* top-left reco + fresh badge */}
        <div className="absolute left-2 top-2 flex flex-col items-start gap-1">
          <RecoBadge reco={reco} pulse />
          {fresh && (
            <span className="rounded-md border border-cyan-400/50 bg-cyan-400/15 px-1.5 py-0.5 text-[10px] font-bold text-cyan-400 backdrop-blur-sm">
              🆕 NEW
            </span>
          )}
        </div>

        {/* top-right score */}
        {a && (
          <div className="absolute right-2 top-2 rounded-md border border-line-hi bg-black/50 px-2 py-1 backdrop-blur-sm">
            <span className={`mono text-sm font-bold tabular-nums ${scoreColor}`}>
              {a.score_total.toFixed(0)}
            </span>
          </div>
        )}

        {/* bottom discount ribbon */}
        {a && a.discount_percent > 0 && (
          <div className="absolute bottom-2 right-2 rounded-md bg-buy/90 px-2 py-0.5 text-[11px] font-bold text-black">
            −{a.discount_percent.toFixed(0)}%
          </div>
        )}
      </Link>

      {/* Body */}
      <div className="flex flex-1 flex-col gap-2 p-3">
        <Link href={`/gift/${gift.gift_id}`} className="min-w-0">
          <div className="truncate text-sm font-semibold text-text-primary group-hover:text-cyan-400 transition">
            {gift.model_name || gift.collection_name}
          </div>
          <div className="mono truncate text-[11px] text-text-muted">
            {gift.collection_name} · #{gift.number}
          </div>
        </Link>

        {/* rarity + harmony chips */}
        <div className="flex flex-wrap gap-1">
          {gift.model_rarity_per_mille !== null && (
            <span className="chip !px-2 !py-0.5 text-[10px]">M {gift.model_rarity_per_mille}‰</span>
          )}
          {gift.backdrop_rarity_per_mille !== null && (
            <span className="chip !px-2 !py-0.5 text-[10px]">B {gift.backdrop_rarity_per_mille}‰</span>
          )}
          {a && a.visual_harmony_score !== null && a.visual_harmony_score >= 7 && (
            <span
              className="chip !px-2 !py-0.5 text-[10px] !border-buy/30 !bg-buy/5"
              title="Гармония фон↔модель"
            >
              🎨 {a.visual_harmony_score.toFixed(1)}
            </span>
          )}
          {a?.is_beautiful_number && (
            <span
              className="chip !px-2 !py-0.5 text-[10px] !border-cyan-400/30 !bg-cyan-400/5"
              title="Красивый номер"
            >
              🔢
            </span>
          )}
        </div>

        {/* price row */}
        <div className="mt-auto flex items-end justify-between pt-1">
          <div>
            <div className="mono text-base font-bold tabular-nums text-text-primary">
              {gift.sale_price_ton.toFixed(2)}
              <span className="ml-1 text-[10px] font-normal text-text-muted">TON</span>
            </div>
            {gift.floor_price_ton > 0 && (
              <div className="mono text-[10px] text-text-muted">
                floor {gift.floor_price_ton.toFixed(2)}
              </div>
            )}
            {gift.collection_floor_ton > 0 && (
              <div className="mono text-[10px] text-text-muted/70" title="Флор коллекции">
                кол. {gift.collection_floor_ton.toFixed(1)}
              </div>
            )}
          </div>
          <a
            href={mrktUrl(gift)}
            target="_blank"
            rel="noopener noreferrer"
            title="Купить на MRKT"
            onClick={(e) => e.stopPropagation()}
            className="flex h-8 w-8 items-center justify-center rounded-md border border-line-hi bg-white/[0.03] text-text-secondary transition hover:border-cyan-400/60 hover:text-cyan-400"
          >
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>
    </div>
  );
}

