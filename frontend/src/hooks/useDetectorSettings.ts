"use client";

import { useState } from "react";
import type { BackendConfig, ParamSpec } from "@/lib/types";

type Overrides = Record<string, Record<string, string>>;

function parse(raw: string, spec: ParamSpec): number | null {
  if (raw.trim() === "") return null;
  const value = Number(raw);
  if (!Number.isFinite(value) || value < 0) return null;
  if (spec.type === "int" && !Number.isInteger(value)) return null;
  return value;
}

export function useDetectorSettings(config: BackendConfig | null) {
  const [selected, setSelected] = useState<string | null>(null);
  const [overrides, setOverrides] = useState<Overrides>({});

  const detectors = config?.detectors ?? [];
  const name = selected ?? config?.default_detector;
  const detector = detectors.find((item) => item.name === name) ?? detectors[0] ?? null;
  const edited = detector ? (overrides[detector.name] ?? {}) : {};

  const values: Record<string, string> = {};
  const errors: Record<string, boolean> = {};
  const params: Record<string, number> = {};
  for (const spec of detector?.params ?? []) {
    const raw = edited[spec.name] ?? String(spec.default);
    const value = parse(raw, spec);
    values[spec.name] = raw;
    errors[spec.name] = value === null;
    if (value !== null && value !== spec.default) params[spec.name] = value;
  }

  function setValue(param: string, raw: string) {
    if (!detector) return;
    setOverrides((current) => ({
      ...current,
      [detector.name]: { ...current[detector.name], [param]: raw },
    }));
  }

  function reset() {
    if (!detector) return;
    setOverrides((current) => ({ ...current, [detector.name]: {} }));
  }

  return {
    detectors,
    detector,
    values,
    errors,
    params,
    valid: !Object.values(errors).some(Boolean),
    modified: Object.keys(params).length > 0,
    select: setSelected,
    setValue,
    reset,
  };
}

export type DetectorSettings = ReturnType<typeof useDetectorSettings>;
