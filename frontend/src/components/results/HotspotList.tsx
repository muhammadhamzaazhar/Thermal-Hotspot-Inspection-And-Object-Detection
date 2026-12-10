import { HotspotCrop } from "@/components/results/HotspotCrop";
import { Panel } from "@/components/ui/Panel";
import { SeverityTag } from "@/components/ui/SeverityTag";
import { severityTone } from "@/components/ui/severity";
import { formatDelta, formatTemp, plural } from "@/lib/format";
import type { Focus, InspectionResult, SeverityBand } from "@/lib/types";

type HotspotListProps = {
  result: InspectionResult;
  bands: SeverityBand[];
  focus: Focus;
  onFocus: (focus: Focus) => void;
};

export function HotspotList({ result, bands, focus, onFocus }: HotspotListProps) {
  const labels = new Map(bands.map((band) => [band.id, band.label]));
  const equipment = new Map(result.equipment.map((item) => [item.id, item.label]));

  return (
    <Panel title="Findings" meta={result.hotspots.length > 1 ? `${plural(result.hotspots.length, "hotspot")}, hottest first` : undefined}>
      {result.hotspots.length === 0 ? (
        <p className="rounded-lg border border-dashed border-line-strong px-4 py-4 text-[13px] leading-relaxed text-ink-mute">
          No hotspots crossed the threshold.
        </p>
      ) : (
        <ul className="space-y-2">
          {result.hotspots.map((spot) => {
            const active = focus?.kind === "hotspot" && focus.id === spot.id;
            const host = spot.equipment_id ? equipment.get(spot.equipment_id) : null;
            const tone = severityTone[spot.severity];
            return (
              <li key={spot.id}>
                <button
                  type="button"
                  onMouseEnter={() => onFocus({ kind: "hotspot", id: spot.id })}
                  onMouseLeave={() => onFocus(null)}
                  onFocus={() => onFocus({ kind: "hotspot", id: spot.id })}
                  onBlur={() => onFocus(null)}
                  className={`grid w-full grid-cols-[4.5rem_minmax(0,1fr)_auto] items-center gap-3 rounded-lg border bg-surface p-2 pr-3.5 text-left transition-colors ${
                    active ? "border-ink-mute bg-paper" : "border-line hover:border-line-strong"
                  }`}
                >
                  <HotspotCrop thermal={result.thermal} box={spot.grid_box} border={tone.border} />
                  <span className="min-w-0">
                    <span className="flex items-baseline gap-2">
                      <span className={`font-mono text-[12px] font-medium ${tone.text}`}>{spot.id}</span>
                      <span className={`truncate text-[14px] font-medium ${host ? "" : "text-ink-soft"}`}>
                        {host ?? "No equipment match"}
                      </span>
                    </span>
                    <span className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-0.5">
                      <SeverityTag severity={spot.severity} label={labels.get(spot.severity) ?? spot.severity} />
                      <span
                        className="font-mono text-[12px] text-ink-mute tabular-nums"
                        title={`${formatDelta(spot.delta)} over the scene median, ${spot.pixels} thermal pixels`}
                      >
                        {formatDelta(spot.delta)} · {spot.pixels.toLocaleString()} px
                      </span>
                    </span>
                  </span>
                  <span className="font-mono text-[16px] tabular-nums">{formatTemp(spot.peak)}</span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </Panel>
  );
}
