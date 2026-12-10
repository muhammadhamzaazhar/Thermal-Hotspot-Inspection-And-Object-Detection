import type { Box, Size } from "@/lib/types";

export type Rect = { left: number; top: number; width: number; height: number };

export function toRect(box: Box, region: Box): Rect {
  return {
    left: ((box.x - region.x) / region.w) * 100,
    top: ((box.y - region.y) / region.h) * 100,
    width: (box.w / region.w) * 100,
    height: (box.h / region.h) * 100,
  };
}

export function rectStyle(rect: Rect) {
  return {
    left: `${rect.left}%`,
    top: `${rect.top}%`,
    width: `${rect.width}%`,
    height: `${rect.height}%`,
  };
}

export function gridToPhoto(box: Box, grid: Size, fov: Box): Box {
  return {
    x: fov.x + (box.x / grid.width) * fov.w,
    y: fov.y + (box.y / grid.height) * fov.h,
    w: (box.w / grid.width) * fov.w,
    h: (box.h / grid.height) * fov.h,
  };
}

function clamp(value: number, low: number, high: number): number {
  return Math.min(high, Math.max(low, value));
}

export function cropAround(box: Box, grid: Size, aspect: number, margin = 1.8, minWidth = 16): Box {
  let w = Math.max(box.w * margin, box.h * margin * aspect, minWidth);
  w = Math.min(w, grid.width, grid.height * aspect);
  const h = w / aspect;
  const x = clamp(box.x + box.w / 2 - w / 2, 0, grid.width - w);
  const y = clamp(box.y + box.h / 2 - h / 2, 0, grid.height - h);
  return { x, y, w, h };
}

export function fraction(value: number, low: number, high: number): number {
  if (high <= low) return 0;
  return Math.min(1, Math.max(0, (value - low) / (high - low)));
}
