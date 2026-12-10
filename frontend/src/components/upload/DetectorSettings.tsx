"use client";

import { Segmented } from "@/components/ui/Segmented";
import { NumberField } from "@/components/upload/NumberField";
import type { DetectorSettings as Settings } from "@/hooks/useDetectorSettings";
import { humanize } from "@/lib/format";

export function DetectorSettings({ settings }: { settings: Settings }) {
  const { detectors, detector, values, errors } = settings;

  if (!detector) {
    return <p className="text-[13px] text-ink-mute">Waiting for the inspection service.</p>;
  }

  return (
    <div className="space-y-4">
      <Segmented
        label="Hotspot detector"
        stretch
        value={detector.name}
        onChange={settings.select}
        options={detectors.map((item) => ({ value: item.name, label: humanize(item.name) }))}
      />
      <p className="text-[13px] leading-relaxed text-ink-soft">{detector.summary}.</p>
      <div className="grid grid-cols-2 gap-3">
        {detector.params.map((param) => (
          <NumberField
            key={`${detector.name}-${param.name}`}
            id={`${detector.name}-${param.name}`}
            label={humanize(param.name)}
            unit={param.unit}
            value={values[param.name]}
            step={param.type === "int" ? 1 : 0.5}
            invalid={errors[param.name]}
            onChange={(value) => settings.setValue(param.name, value)}
          />
        ))}
      </div>
      {!settings.valid && (
        <p className="text-[12.5px] text-major">Use zero or a positive number. Pixel counts must be whole.</p>
      )}
      {settings.modified && (
        <button
          type="button"
          onClick={settings.reset}
          className="text-[12.5px] text-ink-soft underline decoration-line-strong underline-offset-2 hover:text-ink"
        >
          Restore defaults
        </button>
      )}
    </div>
  );
}
