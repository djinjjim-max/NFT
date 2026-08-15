"use client";

import { Filter, X } from "lucide-react";
import type { CollectionRow } from "@/lib/types";

export interface FilterState {
  collection: string;
  recommendation: string;
  hide_skip: boolean;
  beautiful_number: boolean;
  min_score: string;
  min_harmony: string;
  min_price: string;
  max_price: string;
  min_collection_floor: string;
  max_collection_floor: string;
  min_volume: string;
  sort_by: string;
}

export const DEFAULT_FILTERS: FilterState = {
  collection: "",
  recommendation: "",
  hide_skip: true,
  beautiful_number: false,
  min_score: "",
  min_harmony: "",
  min_price: "",
  max_price: "",
  min_collection_floor: "",
  max_collection_floor: "",
  min_volume: "",
  sort_by: "score",
};

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-1 min-w-0">
      <span className="text-[10px] uppercase tracking-widest text-text-muted">{label}</span>
      {children}
    </label>
  );
}

const inputClass =
  "h-9 min-w-0 rounded-md border border-line-hi bg-white/[0.02] px-3 text-sm text-text-primary outline-none transition focus:border-cyan-400/60 focus:bg-white/[0.04]";

export function Filters({
  value,
  onChange,
  collections,
}: {
  value: FilterState;
  onChange: (next: FilterState) => void;
  collections: CollectionRow[];
}) {
  function set<K extends keyof FilterState>(key: K, v: FilterState[K]) {
    onChange({ ...value, [key]: v });
  }

  const isDirty = JSON.stringify(value) !== JSON.stringify(DEFAULT_FILTERS);

  return (
    <div className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-text-primary">
          <Filter className="h-4 w-4 text-cyan-400" />
          Фильтры
        </div>
        <div className="flex items-center gap-4">
          <label className="flex cursor-pointer items-center gap-2 text-xs text-text-secondary hover:text-text-primary">
            <input
              type="checkbox"
              checked={value.beautiful_number}
              onChange={(e) => set("beautiful_number", e.target.checked)}
              className="h-3.5 w-3.5 accent-cyan-400"
            />
            🔢 Красивый номер
          </label>
          <label className="flex cursor-pointer items-center gap-2 text-xs text-text-secondary hover:text-text-primary">
            <input
              type="checkbox"
              checked={!value.hide_skip}
              onChange={(e) => set("hide_skip", !e.target.checked)}
              className="h-3.5 w-3.5 accent-cyan-400"
            />
            Показать SKIP
          </label>
          {isDirty && (
            <button
              onClick={() => onChange(DEFAULT_FILTERS)}
              className="flex items-center gap-1 text-xs text-text-secondary hover:text-text-primary"
            >
              <X className="h-3 w-3" />
              Сбросить
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Field label="Коллекция">
          <select
            className={inputClass}
            value={value.collection}
            onChange={(e) => set("collection", e.target.value)}
          >
            <option value="">Все коллекции</option>
            {collections.map((c) => (
              <option key={c.name} value={c.name}>
                {c.name} · {c.count}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Рекомендация">
          <select
            className={inputClass}
            value={value.recommendation}
            onChange={(e) => set("recommendation", e.target.value)}
          >
            <option value="">BUY + WATCH</option>
            <option value="BUY">🔥 только BUY</option>
            <option value="WATCH">👀 только WATCH</option>
          </select>
        </Field>

        <Field label="Min score">
          <select
            className={inputClass}
            value={value.min_score}
            onChange={(e) => set("min_score", e.target.value)}
          >
            <option value="">—</option>
            <option value="30">30+</option>
            <option value="35">35+</option>
            <option value="40">40+</option>
          </select>
        </Field>

        <Field label="🎨 Гармония фон↔модель">
          <select
            className={inputClass}
            value={value.min_harmony}
            onChange={(e) => set("min_harmony", e.target.value)}
          >
            <option value="">Любая</option>
            <option value="7">7+ гармонично</option>
            <option value="8">8+ отлично</option>
            <option value="9">9+ идеально</option>
          </select>
        </Field>

        <Field label="Min цена (TON)">
          <input
            type="number"
            min={0}
            step={0.1}
            placeholder="0"
            className={inputClass}
            value={value.min_price}
            onChange={(e) => set("min_price", e.target.value)}
          />
        </Field>

        <Field label="Max цена (TON)">
          <input
            type="number"
            min={0}
            step={0.1}
            placeholder="∞"
            className={inputClass}
            value={value.max_price}
            onChange={(e) => set("max_price", e.target.value)}
          />
        </Field>

        <Field label="Флор коллекции: от (TON)">
          <input
            type="number"
            min={0}
            step={1}
            placeholder="0"
            className={inputClass}
            value={value.min_collection_floor}
            onChange={(e) => set("min_collection_floor", e.target.value)}
          />
        </Field>

        <Field label="Флор коллекции: до (TON)">
          <input
            type="number"
            min={0}
            step={1}
            placeholder="∞"
            className={inputClass}
            value={value.max_collection_floor}
            onChange={(e) => set("max_collection_floor", e.target.value)}
          />
        </Field>

        <Field label="Мин. объём коллекции (TON)">
          <input
            type="number"
            min={0}
            step={100}
            placeholder="0"
            className={inputClass}
            value={value.min_volume}
            onChange={(e) => set("min_volume", e.target.value)}
          />
        </Field>

        <Field label="Сортировка">
          <select
            className={inputClass}
            value={value.sort_by}
            onChange={(e) => set("sort_by", e.target.value)}
          >
            <option value="score">По score</option>
            <option value="new">🆕 Недавно выставленные</option>
            <option value="harmony">🎨 По гармонии</option>
            <option value="discount">По скидке</option>
            <option value="volume">По объёму коллекции</option>
            <option value="collection_floor">По флору коллекции</option>
            <option value="price_asc">Цена ↑</option>
            <option value="price_desc">Цена ↓</option>
            <option value="recent">Недавние</option>
          </select>
        </Field>
      </div>
    </div>
  );
}
