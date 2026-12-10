import { fraction } from "@/lib/geometry";
import { formatTemp } from "@/lib/format";
import type { ThermalData } from "@/lib/types";

const TICKS = 5;

type ThermalScaleProps = { thermal: ThermalData; marker: number | null };

export function ThermalScale({ thermal, marker }: ThermalScaleProps) {
  const { low, high } = thermal.range;
  const ticks = Array.from({ length: TICKS }, (_, index) => low + (index / (TICKS - 1)) * (high - low));
  const position = (value: number) => `${fraction(value, low, high) * 100}%`;

  return (
    <div className="min-w-0">
      <div className="relative">
        <div
          className="h-2 rounded-[2px]"
          style={{ background: `linear-gradient(to right, ${thermal.palette.join(", ")})` }}
        />
        <span
          className="absolute top-full mt-0.5 h-1.5 w-px bg-ink-soft"
          style={{ left: position(thermal.reference) }}
          title={`Scene median ${formatTemp(thermal.reference)}`}
        />
        {marker !== null && (
          <span
            className="absolute -top-1 h-4 w-[3px] -translate-x-1/2 rounded-[1px] border border-surface bg-ink"
            style={{ left: position(marker) }}
          />
        )}
      </div>
      <div className="mt-2 flex justify-between font-mono text-[11.5px] tabular-nums text-ink-mute">
        {ticks.map((tick, index) => (
          <span key={index}>
            {index === 0 ? "≤ " : index === TICKS - 1 ? "≥ " : ""}
            {String(Math.round(tick) || 0).replace("-", "−")}°
          </span>
        ))}
      </div>
    </div>
  );
}
