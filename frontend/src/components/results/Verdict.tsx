import { Button } from "@/components/ui/Button";
import { AlertIcon, DownloadIcon, ShieldCheckIcon, SlidersIcon } from "@/components/ui/icons";
import { severityRank, severityTone } from "@/components/ui/severity";
import { formatClock, formatDelta, formatMs, formatTemp, humanize, plural } from "@/lib/format";
import { downloadReport } from "@/lib/report";
import type { DetectorSpec, InspectionResult, SeverityBand } from "@/lib/types";

function placement(result: InspectionResult): string {
  const { hotspots } = result;
  const matched = hotspots.filter((spot) => spot.equipment_id !== null).length;
  if (!result.scene) return "";
  if (matched === 0) return hotspots.length === 1 ? "It isn't on detected equipment." : "None sit on detected equipment.";
  if (matched === hotspots.length) return hotspots.length === 1 ? "It sits on detected equipment." : "All sit on detected equipment.";
  return `${matched} of ${hotspots.length} sit on detected equipment.`;
}

function metadataValue(result: InspectionResult, group: string, label: string): string | undefined {
  return result.metadata.find((item) => item.title === group)?.items.find((item) => item.label === label)?.value;
}

function describeDetector(result: InspectionResult, specs: DetectorSpec[]): string {
  const spec = specs.find((item) => item.name === result.detector.name);
  const params = Object.entries(result.detector.params).map(([name, value]) => {
    const unit = spec?.params.find((param) => param.name === name)?.unit;
    return `${humanize(name).toLowerCase()} ${value}${unit ? ` ${unit}` : ""}`;
  });
  return [`${humanize(result.detector.name)} detector`, ...params].join(", ");
}

type VerdictProps = {
  result: InspectionResult;
  bands: SeverityBand[];
  detectors: DetectorSpec[];
  onOpenSettings: () => void;
};

export function Verdict({ result, bands, detectors, onOpenSettings }: VerdictProps) {
  const { hotspots, thermal } = result;
  const worst = hotspots.length
    ? hotspots.reduce((a, b) => (severityRank[b.severity] > severityRank[a.severity] ? b : a))
    : null;
  const hottest = hotspots.length ? hotspots.reduce((a, b) => (b.peak > a.peak ? b : a)) : null;
  const band = worst ? bands.find((item) => item.id === worst.severity) : null;
  const tone = worst ? severityTone[worst.severity] : null;

  const title = worst
    ? `${band?.label ?? humanize(worst.severity)} found`
    : "No hotspots found";
  const body = hottest
    ? `${plural(hotspots.length, "hotspot")}. The hottest is ${formatTemp(hottest.peak)}, ${formatDelta(hottest.delta)} over the scene median. ${placement(result)}`
    : `Nothing rose above the detector threshold. Scene max ${formatTemp(thermal.stats.max)}, median ${formatTemp(thermal.reference)}.`;

  const facts = [
    metadataValue(result, "Camera", "Model"),
    metadataValue(result, "Camera", "Captured"),
    describeDetector(result, detectors),
    `processed ${formatClock(result.processed_at)} in ${formatMs(result.timings.total)}`,
  ].filter(Boolean);

  return (
    <section>
      <div
        className={`flex flex-col gap-3 rounded-xl border px-4 py-3.5 sm:flex-row sm:items-center sm:gap-4 sm:px-5 ${
          tone ? `${tone.tint} ${tone.edge}` : "border-ok-edge bg-ok-tint"
        }`}
      >
        <div className="flex min-w-0 flex-1 items-start gap-3">
          {worst ? (
            <AlertIcon className={`mt-0.5 size-5 shrink-0 ${tone?.text}`} />
          ) : (
            <ShieldCheckIcon className="mt-0.5 size-5 shrink-0 text-moss" />
          )}
          <div className="min-w-0">
            <h1 className={`text-[16px] font-semibold tracking-[-0.01em] ${tone ? tone.text : "text-moss"}`}>{title}</h1>
            <p className="mt-0.5 text-[13.5px] leading-relaxed text-ink-soft">{body}</p>
          </div>
        </div>
        <div className="flex shrink-0 gap-2 pl-8 sm:pl-0">
          {!worst && (
            <Button size="sm" onClick={onOpenSettings}>
              <SlidersIcon className="size-4" />
              Adjust detector
            </Button>
          )}
          <Button size="sm" onClick={() => downloadReport(result)} aria-label="Download report as JSON">
            <DownloadIcon className="size-4" />
            Report
          </Button>
        </div>
      </div>

      <p className="mt-2.5 flex flex-wrap gap-x-2 gap-y-1 px-1 text-[12.5px] text-ink-mute">
        <span className="font-mono font-medium text-ink-soft">{result.file}</span>
        {facts.map((fact) => (
          <span key={fact} className="flex gap-2">
            <span aria-hidden>·</span>
            {fact}
          </span>
        ))}
      </p>
    </section>
  );
}
