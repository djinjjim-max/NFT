"use client";

import { Flame, Layers, Percent, Trophy } from "lucide-react";
import type { DashboardStats } from "@/lib/types";

function Card({
  icon,
  label,
  value,
  accent,
  hint,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  accent: string;
  hint?: string;
}) {
  return (
    <div className="panel p-5 relative overflow-hidden group hover:bg-bg-panelHi transition">
      <div
        className="absolute -top-8 -right-8 h-24 w-24 rounded-full opacity-20 blur-2xl group-hover:opacity-30 transition"
        style={{ background: accent }}
      />
      <div className="flex items-start justify-between">
        <div>
          <div className="text-[11px] uppercase tracking-widest text-text-muted mb-2">{label}</div>
          <div className="mono text-3xl font-bold tabular-nums">{value}</div>
          {hint && <div className="text-xs text-text-secondary mt-1">{hint}</div>}
        </div>
        <div
          className="flex h-9 w-9 items-center justify-center rounded-lg border border-line-hi"
          style={{ color: accent, background: `${accent}15` }}
        >
          {icon}
        </div>
      </div>
    </div>
  );
}

export function StatsCards({ stats }: { stats: DashboardStats | null }) {
  if (!stats) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="panel h-32 animate-pulse" />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
      <Card
        icon={<Flame className="h-5 w-5" />}
        label="BUY сигналов"
        value={String(stats.recommendations.BUY)}
        accent="#00ffa3"
        hint={`${stats.recommendations.WATCH} watch · ${stats.recommendations.SKIP} skip`}
      />
      <Card
        icon={<Layers className="h-5 w-5" />}
        label="Всего на продаже"
        value={stats.total_on_sale.toLocaleString()}
        accent="#00d4ff"
        hint={`${stats.collections_count} коллекций`}
      />
      <Card
        icon={<Percent className="h-5 w-5" />}
        label="Средняя скидка"
        value={`${stats.avg_discount_percent}%`}
        accent="#ffb800"
        hint="от floor price"
      />
      <Card
        icon={<Trophy className="h-5 w-5" />}
        label="Лучший score"
        value={stats.best_score.toFixed(0)}
        accent="#ff5eaa"
        hint="из 100 возможных"
      />
    </div>
  );
}
