import type { Focus, InspectionResult } from "@/lib/types";

export type Highlight = { hotspots: Set<number>; equipment: Set<number> } | null;

export function highlightFor(focus: Focus, result: InspectionResult): Highlight {
  if (!focus) return null;
  if (focus.kind === "hotspot") {
    const spot = result.hotspots.find((item) => item.id === focus.id);
    return {
      hotspots: new Set([focus.id]),
      equipment: new Set(spot?.equipment_id ? [spot.equipment_id] : []),
    };
  }
  const item = result.equipment.find((entry) => entry.id === focus.id);
  return {
    hotspots: new Set(item?.hotspot_ids ?? []),
    equipment: new Set([focus.id]),
  };
}
