import { Panel } from "@/components/ui/Panel";
import { formatPercent, formatTemp } from "@/lib/format";
import type { EquipmentModel, Focus, InspectionResult } from "@/lib/types";

type EquipmentListProps = {
  result: InspectionResult;
  model: EquipmentModel;
  focus: Focus;
  onFocus: (focus: Focus) => void;
};

function Note({ children }: { children: string }) {
  return (
    <p className="rounded-lg border border-dashed border-line-strong px-4 py-3.5 text-[13px] leading-relaxed text-ink-mute">
      {children}
    </p>
  );
}

export function EquipmentList({ result, model, focus, onFocus }: EquipmentListProps) {
  if (!result.scene) {
    return (
      <Panel title="Equipment">
        <Note>This file has no embedded photo, so equipment detection was skipped.</Note>
      </Panel>
    );
  }

  return (
    <Panel title="Equipment" meta={`min. ${formatPercent(model.confidence)} confidence`}>
      {result.equipment.length === 0 ? (
        <Note>{`None of the ${model.classes.length} trained classes were found in the photo.`}</Note>
      ) : (
        <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line bg-surface">
          {result.equipment.map((item) => {
            const active = focus?.kind === "equipment" && focus.id === item.id;
            return (
              <li key={item.id}>
                <button
                  type="button"
                  onMouseEnter={() => onFocus({ kind: "equipment", id: item.id })}
                  onMouseLeave={() => onFocus(null)}
                  onFocus={() => onFocus({ kind: "equipment", id: item.id })}
                  onBlur={() => onFocus(null)}
                  className={`grid w-full grid-cols-[2rem_minmax(0,1fr)_auto] items-center gap-2 px-3.5 py-2.5 text-left transition-colors ${
                    active ? "bg-paper" : "hover:bg-paper"
                  }`}
                >
                  <span className="font-mono text-[12px] font-medium text-verdigris">E{item.id}</span>
                  <span className="min-w-0">
                    <span className="block truncate text-[13.5px] font-medium">{item.label}</span>
                    <span className="mt-0.5 block text-[12px] text-ink-mute">
                      {formatPercent(item.confidence)} confidence
                      {item.hotspot_ids.length > 0 && (
                        <span className="text-ember"> · hotspot {item.hotspot_ids.join(", ")}</span>
                      )}
                    </span>
                  </span>
                  <span className="text-right">
                    <span className="block font-mono text-[14px] tabular-nums">{formatTemp(item.max_temp)}</span>
                    <span className="text-[12px] text-ink-mute">{item.max_temp === null ? "outside frame" : "peak"}</span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </Panel>
  );
}
