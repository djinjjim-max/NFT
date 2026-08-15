"use client";

import { Activity, RefreshCw, Zap, Radar } from "lucide-react";
import { useEffect, useState } from "react";
import { getHealth, triggerCollection, type ScanStatus } from "@/lib/api";

export function Header() {
  const [health, setHealth] = useState<{
    has_token: boolean;
    collect_interval_minutes: number;
    scan?: ScanStatus;
  } | null>(null);
  const [busy, setBusy] = useState(false);
  const [now, setNow] = useState<Date | null>(null);

  useEffect(() => {
    const poll = () => getHealth().then(setHealth).catch(() => setHealth(null));
    poll();
    setNow(new Date());
    const t = setInterval(() => setNow(new Date()), 1000);
    const h = setInterval(poll, 15000); // refresh scan status live
    return () => {
      clearInterval(t);
      clearInterval(h);
    };
  }, []);

  const online = !!health;

  async function refresh() {
    if (busy) return;
    setBusy(true);
    try {
      await triggerCollection();
      window.location.reload();
    } catch {
      setBusy(false);
    }
  }

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-bg-base/70 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between px-6 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-buy shadow-glow">
            <Zap className="h-5 w-5 text-black" strokeWidth={2.5} />
          </div>
          <div>
            <div className="text-[15px] font-bold tracking-tight">
              MRKT <span className="text-cyan-400">Analyzer</span>
            </div>
            <div className="text-[11px] text-text-muted mono">Telegram Gifts Terminal · v0.1</div>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="hidden md:flex items-center gap-2 chip">
            <Activity className={`h-3 w-3 ${online ? "text-buy" : "text-skip"}`} />
            <span className={online ? "text-buy" : "text-text-muted"}>
              {online ? "API online" : "API offline"}
            </span>
          </div>

          {health?.scan?.enabled && (
            <div
              className="hidden md:flex items-center gap-2 chip"
              title={`Скан каждые ${health.scan.interval_seconds}с · новых сегодня: ${health.scan.new_today}`}
            >
              <Radar className="h-3 w-3 text-cyan-400 animate-pulse" />
              <span className="text-text-secondary">скан</span>
              <span className="mono text-cyan-400">+{health.scan.new_today}</span>
            </div>
          )}

          {health && (
            <div className="hidden lg:flex items-center gap-2 chip">
              <span className="text-text-muted">interval</span>
              <span className="mono text-text-primary">{health.collect_interval_minutes}m</span>
            </div>
          )}

          {now && (
            <div className="hidden sm:block chip mono">
              {now.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
            </div>
          )}

          <button
            onClick={refresh}
            disabled={busy || !online || (health && !health.has_token) === true}
            className="flex items-center gap-2 rounded-lg border border-line-hi bg-white/[0.03] px-3 py-1.5 text-xs font-semibold text-text-primary hover:bg-white/[0.06] disabled:opacity-40 disabled:cursor-not-allowed transition"
            title={!health?.has_token ? "MRKT_TOKEN не задан в .env" : "Собрать данные сейчас"}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />
            {busy ? "Собираем..." : "Обновить"}
          </button>
        </div>
      </div>
    </header>
  );
}
