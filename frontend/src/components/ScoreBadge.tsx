import type { Recommendation } from "@/lib/types";

const RECO_STYLES: Record<Recommendation, { bg: string; text: string; border: string; label: string; emoji: string }> = {
  BUY: {
    bg: "bg-buy/10",
    text: "text-buy",
    border: "border-buy/40",
    label: "BUY",
    emoji: "🔥",
  },
  WATCH: {
    bg: "bg-watch/10",
    text: "text-watch",
    border: "border-watch/40",
    label: "WATCH",
    emoji: "👀",
  },
  SKIP: {
    bg: "bg-white/[0.03]",
    text: "text-text-muted",
    border: "border-line",
    label: "SKIP",
    emoji: "⏭️",
  },
};

export function RecoBadge({ reco, pulse = false }: { reco: Recommendation; pulse?: boolean }) {
  const s = RECO_STYLES[reco];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-bold tracking-wider ${s.bg} ${s.text} ${s.border} ${pulse && reco === "BUY" ? "pulse-buy" : ""}`}
    >
      <span>{s.emoji}</span>
      {s.label}
    </span>
  );
}

export function ScorePill({ score }: { score: number }) {
  const color =
    score >= 85 ? "from-buy to-cyan-400"
    : score >= 70 ? "from-watch to-amber-500"
    : "from-skip to-text-muted";
  const textColor = score >= 85 ? "text-buy" : score >= 70 ? "text-watch" : "text-text-secondary";
  return (
    <div className="flex items-center gap-2">
      <div className={`mono text-lg font-bold tabular-nums ${textColor}`}>
        {score.toFixed(0)}
      </div>
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-white/5">
        <div
          className={`h-full bg-gradient-to-r ${color} transition-all`}
          style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
        />
      </div>
    </div>
  );
}
