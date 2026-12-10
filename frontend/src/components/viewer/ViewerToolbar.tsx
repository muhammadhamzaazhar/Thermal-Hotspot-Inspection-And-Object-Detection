import { Segmented } from "@/components/ui/Segmented";

export type ViewMode = "composite" | "thermal" | "photo";

export type Layers = { hotspots: boolean; equipment: boolean; fov: boolean };

type LayerToggleProps = {
  label: string;
  swatch: string;
  pressed: boolean;
  disabled?: boolean;
  onToggle: () => void;
};

function LayerToggle({ label, swatch, pressed, disabled = false, onToggle }: LayerToggleProps) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      disabled={disabled}
      onClick={onToggle}
      className={`flex h-8 items-center gap-2 rounded-md border px-2.5 text-[13px] whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${
        pressed ? "border-line-strong bg-surface text-ink" : "border-transparent text-ink-mute hover:text-ink-soft"
      }`}
    >
      <span className={`size-2.5 rounded-[2px] ${pressed ? swatch : "border border-line-strong bg-transparent"}`} />
      {label}
    </button>
  );
}

type ViewerToolbarProps = {
  mode: ViewMode;
  hasScene: boolean;
  layers: Layers;
  opacity: number;
  onMode: (mode: ViewMode) => void;
  onLayers: (layers: Layers) => void;
  onOpacity: (opacity: number) => void;
};

export function ViewerToolbar({ mode, hasScene, layers, opacity, onMode, onLayers, onOpacity }: ViewerToolbarProps) {
  const toggle = (key: keyof Layers) => onLayers({ ...layers, [key]: !layers[key] });

  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 border-t border-line px-3 py-2.5">
      <Segmented
        label="View"
        value={mode}
        onChange={onMode}
        options={[
          { value: "composite", label: "Composite", disabled: !hasScene },
          { value: "thermal", label: "Thermal" },
          { value: "photo", label: "Photo", disabled: !hasScene },
        ]}
      />
      <div className="flex items-center gap-1" role="group" aria-label="Layers">
        <LayerToggle label="Hotspots" swatch="bg-probable" pressed={layers.hotspots} onToggle={() => toggle("hotspots")} />
        <LayerToggle
          label="Equipment"
          swatch="bg-verdigris"
          pressed={layers.equipment && hasScene}
          disabled={!hasScene}
          onToggle={() => toggle("equipment")}
        />
        <LayerToggle
          label="Thermal frame"
          swatch="bg-ink-soft"
          pressed={layers.fov && hasScene && mode !== "thermal"}
          disabled={!hasScene || mode === "thermal"}
          onToggle={() => toggle("fov")}
        />
      </div>
      <label
        aria-hidden={mode !== "composite"}
        className={`ml-auto flex items-center gap-2.5 text-[13px] text-ink-soft ${mode === "composite" ? "" : "invisible"}`}
      >
        Overlay
        <input
          type="range"
          min={0}
          max={100}
          value={opacity}
          disabled={mode !== "composite"}
          onChange={(event) => onOpacity(Number(event.target.value))}
          className="range w-24"
        />
        <span className="w-9 text-right font-mono text-[12px] tabular-nums">{opacity}%</span>
      </label>
    </div>
  );
}
