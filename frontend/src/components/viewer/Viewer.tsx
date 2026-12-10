"use client";

import Image from "next/image";
import { useState, type CSSProperties, type PointerEvent } from "react";
import { severityTone } from "@/components/ui/severity";
import { OverlayBox } from "@/components/viewer/OverlayBox";
import { ThermalScale } from "@/components/viewer/ThermalScale";
import { ViewerToolbar, type Layers, type ViewMode } from "@/components/viewer/ViewerToolbar";
import { highlightFor } from "@/lib/focus";
import { formatPercent, formatTemp } from "@/lib/format";
import { gridToPhoto, rectStyle, toRect } from "@/lib/geometry";
import type { Box, Focus, Hotspot, InspectionResult } from "@/lib/types";

const DEFAULT_OPACITY = 55;

type Cursor = { u: number; v: number; value: number | null; col: number; row: number };

type ViewerProps = {
  result: InspectionResult;
  focus: Focus;
  onFocus: (focus: Focus) => void;
};

export function Viewer({ result, focus, onFocus }: ViewerProps) {
  const { scene, thermal } = result;
  const [mode, setMode] = useState<ViewMode>("composite");
  const [layers, setLayers] = useState<Layers>({ hotspots: true, equipment: true, fov: true });
  const [opacity, setOpacity] = useState(DEFAULT_OPACITY);
  const [cursor, setCursor] = useState<Cursor | null>(null);

  const view: ViewMode = scene ? mode : "thermal";
  const grid = thermal.grid;
  const region: Box = !scene
    ? { x: 0, y: 0, w: grid.width, h: grid.height }
    : view === "thermal"
      ? scene.fov
      : { x: 0, y: 0, w: scene.width, h: scene.height };
  const aspect = region.w / region.h;
  const highlight = highlightFor(focus, result);

  const hotspotBox = (spot: Hotspot): Box =>
    scene ? (spot.photo_box ?? gridToPhoto(spot.grid_box, grid, scene.fov)) : spot.grid_box;

  const emphasis = (set: Set<number> | undefined, id: number) =>
    !highlight ? "normal" : set?.has(id) ? "active" : "dimmed";

  function handlePointer(event: PointerEvent<HTMLDivElement>) {
    const bounds = event.currentTarget.getBoundingClientRect();
    const u = (event.clientX - bounds.left) / bounds.width;
    const v = (event.clientY - bounds.top) / bounds.height;
    const x = region.x + u * region.w;
    const y = region.y + v * region.h;
    const col = Math.floor(scene ? ((x - scene.fov.x) / scene.fov.w) * grid.width : x);
    const row = Math.floor(scene ? ((y - scene.fov.y) / scene.fov.h) * grid.height : y);
    const inside = col >= 0 && row >= 0 && col < grid.width && row < grid.height;
    setCursor({ u, v, col, row, value: inside ? thermal.celsius[row][col] : null });
  }

  const readoutLeft = cursor && cursor.u > 0.8;
  const readoutAbove = cursor && cursor.v > 0.85;

  return (
    <section className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-line bg-surface">
      <div
        className="relative aspect-(--stage-ratio) flex-1 bg-sunken lg:aspect-auto lg:min-h-[max(22rem,calc(100svh-17rem))]"
        style={{ "--stage-ratio": `${region.w} / ${region.h}` } as CSSProperties}
      >
        <div className="absolute inset-2 flex items-center justify-center [container-type:size] sm:inset-3">
        <div
          className="relative cursor-crosshair overflow-hidden rounded-[3px] select-none"
          style={{ aspectRatio: `${region.w} / ${region.h}`, width: `min(100cqw, calc(100cqh * ${aspect}))` }}
          onPointerMove={handlePointer}
          onPointerLeave={() => setCursor(null)}
        >
          <Image
            src={view === "thermal" || !scene ? thermal.image : scene.image}
            alt={view === "thermal" ? "Thermal image" : "Photo from the camera"}
            fill
            unoptimized
            sizes="100vw"
            draggable={false}
            className={view === "thermal" ? "pixelated object-fill" : "object-fill"}
          />

          {view === "composite" && scene && (
            <div className="absolute" style={rectStyle(toRect(scene.fov, region))}>
              <Image
                src={thermal.image}
                alt=""
                fill
                unoptimized
                sizes="100vw"
                draggable={false}
                className="pixelated object-fill"
                style={{ opacity: opacity / 100 }}
              />
            </div>
          )}

          {scene && view !== "thermal" && layers.fov && (
            <div
              className="pointer-events-none absolute border border-dashed border-white/80 shadow-[0_0_0_1px_rgba(0,0,0,0.4)]"
              style={rectStyle(toRect(scene.fov, region))}
            />
          )}

          {scene &&
            layers.equipment &&
            result.equipment.map((item) => (
              <OverlayBox
                key={`equipment-${item.id}`}
                rect={toRect(item.box, region)}
                border="border-verdigris-light"
                chip="bg-verdigris-light text-stage"
                tag={`E${item.id}`}
                detail={`${item.label} · ${formatPercent(item.confidence)}`}
                emphasis={emphasis(highlight?.equipment, item.id)}
                onEnter={() => onFocus({ kind: "equipment", id: item.id })}
                onLeave={() => onFocus(null)}
              />
            ))}

          {layers.hotspots &&
            result.hotspots.map((spot) => (
              <OverlayBox
                key={`hotspot-${spot.id}`}
                rect={toRect(hotspotBox(spot), region)}
                border={severityTone[spot.severity].border}
                chip={severityTone[spot.severity].chip}
                tag={String(spot.id)}
                detail={formatTemp(spot.peak)}
                emphasis={emphasis(highlight?.hotspots, spot.id)}
                onEnter={() => onFocus({ kind: "hotspot", id: spot.id })}
                onLeave={() => onFocus(null)}
              />
            ))}

          {cursor?.value !== null && cursor && (
            <div
              className="pointer-events-none absolute z-20"
              style={{ left: `${cursor.u * 100}%`, top: `${cursor.v * 100}%` }}
            >
              <span
                className={`absolute rounded-[3px] bg-stage/90 px-1.5 py-0.5 font-mono text-[12px] whitespace-nowrap text-white tabular-nums ring-1 ring-white/15 ${
                  readoutLeft ? "right-3" : "left-3"
                } ${readoutAbove ? "bottom-3" : "top-3"}`}
              >
                {formatTemp(cursor.value)}
              </span>
            </div>
          )}
        </div>
        </div>
      </div>

      <ViewerToolbar
        mode={view}
        hasScene={Boolean(scene)}
        layers={layers}
        opacity={opacity}
        onMode={setMode}
        onLayers={setLayers}
        onOpacity={setOpacity}
      />

      <footer className="grid items-center gap-x-8 gap-y-3 border-t border-line px-4 py-3 sm:grid-cols-[minmax(0,1fr)_auto]">
        <ThermalScale thermal={thermal} marker={cursor?.value ?? null} />
        <dl className="grid grid-cols-3 gap-6 text-[12px]">
          <div>
            <dt className="text-ink-mute">Cursor</dt>
            <dd className="font-mono text-[13px] tabular-nums">{cursor?.value != null ? formatTemp(cursor.value) : "–"}</dd>
          </div>
          <div>
            <dt className="text-ink-mute">Median</dt>
            <dd className="font-mono text-[13px] tabular-nums">{formatTemp(thermal.reference)}</dd>
          </div>
          <div>
            <dt className="text-ink-mute">Max</dt>
            <dd className="font-mono text-[13px] tabular-nums">{formatTemp(thermal.stats.max)}</dd>
          </div>
        </dl>
      </footer>
    </section>
  );
}
