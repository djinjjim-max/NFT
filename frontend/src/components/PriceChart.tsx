"use client";

import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { getGiftHistory } from "@/lib/api";
import type { PricePoint } from "@/lib/types";

export function PriceChart({ giftId }: { giftId: string }) {
  const [points, setPoints] = useState<PricePoint[] | null>(null);

  useEffect(() => {
    getGiftHistory(giftId)
      .then((r) => setPoints(r.points))
      .catch(() => setPoints([]));
  }, [giftId]);

  if (points === null) return <div className="panel h-64 animate-pulse" />;

  if (points.length < 2) {
    return (
      <div className="panel flex h-64 items-center justify-center text-text-muted">
        Недостаточно точек истории — данные накапливаются каждые 5 минут.
      </div>
    );
  }

  const data = points.map((p) => ({
    time: new Date(p.t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    price: p.price_ton,
  }));

  return (
    <div className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <div className="text-sm font-semibold">История цены</div>
        <div className="chip mono">{points.length} точек</div>
      </div>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 12, bottom: 0, left: 0 }}>
            <defs>
              <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#00d4ff" stopOpacity={0.4} />
                <stop offset="100%" stopColor="#00d4ff" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="rgba(255,255,255,0.04)" vertical={false} />
            <XAxis
              dataKey="time"
              tick={{ fill: "#5a5a70", fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: "rgba(255,255,255,0.06)" }}
              minTickGap={40}
            />
            <YAxis
              tick={{ fill: "#5a5a70", fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: "rgba(255,255,255,0.06)" }}
              width={48}
              tickFormatter={(v: number) => v.toFixed(1)}
            />
            <Tooltip
              contentStyle={{
                background: "#0f1119",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: 8,
                fontSize: 12,
              }}
              labelStyle={{ color: "#8f8fa6" }}
              itemStyle={{ color: "#00d4ff" }}
              formatter={(v: number) => [`${v.toFixed(3)} TON`, "Цена"]}
            />
            <Area
              type="monotone"
              dataKey="price"
              stroke="#00d4ff"
              strokeWidth={2}
              fill="url(#priceGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
