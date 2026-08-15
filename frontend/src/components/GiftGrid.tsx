"use client";

import { Loader2 } from "lucide-react";
import type { Gift } from "@/lib/types";
import { GiftCard } from "./GiftCard";

export function GiftGrid({
  gifts,
  loading,
  total,
}: {
  gifts: Gift[];
  loading: boolean;
  total: number;
}) {
  return (
    <div>
      <div className="mb-3 flex items-center justify-between">
        <div className="text-sm font-semibold">
          Возможности{" "}
          <span className="text-text-muted mono">
            · {gifts.length}
            {total > gifts.length ? ` из ${total}` : ""}
          </span>
        </div>
        {loading && <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />}
      </div>

      {gifts.length === 0 && !loading ? (
        <div className="panel flex flex-col items-center justify-center py-20 text-center text-text-muted">
          <div className="mb-2 text-3xl">🕳️</div>
          Ничего не найдено. Ослабь фильтры или запусти сбор данных.
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-5 2xl:grid-cols-6">
          {gifts.map((g) => (
            <GiftCard key={g.gift_id} gift={g} />
          ))}
        </div>
      )}
    </div>
  );
}
