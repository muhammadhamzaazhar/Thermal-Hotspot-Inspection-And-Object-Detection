import { cropAround, rectStyle, toRect } from "@/lib/geometry";
import type { Box, ThermalData } from "@/lib/types";

const ASPECT = 4 / 3;

type HotspotCropProps = { thermal: ThermalData; box: Box; border: string };

export function HotspotCrop({ thermal, box, border }: HotspotCropProps) {
  const { grid } = thermal;
  const crop = cropAround(box, grid, ASPECT);

  return (
    <span className="relative block aspect-[4/3] w-full overflow-hidden rounded-[5px] bg-stage">
      <img
        src={thermal.image}
        alt=""
        draggable={false}
        className="pixelated absolute max-w-none"
        style={{
          width: `${(grid.width / crop.w) * 100}%`,
          height: `${(grid.height / crop.h) * 100}%`,
          left: `${(-crop.x / crop.w) * 100}%`,
          top: `${(-crop.y / crop.h) * 100}%`,
        }}
      />
      <span className={`absolute border-[1.5px] ${border}`} style={rectStyle(toRect(box, crop))} />
    </span>
  );
}
