import type { InspectionResult } from "@/lib/types";

export function downloadReport(result: InspectionResult): void {
  const { thermal, scene, ...rest } = result;
  const report = {
    ...rest,
    thermal: {
      grid: thermal.grid,
      range: thermal.range,
      reference: thermal.reference,
      stats: thermal.stats,
    },
    scene: scene ? { width: scene.width, height: scene.height, fov: scene.fov } : null,
  };

  const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${result.file.replace(/\.[^.]+$/, "")}-inspection.json`;
  link.click();
  URL.revokeObjectURL(url);
}
