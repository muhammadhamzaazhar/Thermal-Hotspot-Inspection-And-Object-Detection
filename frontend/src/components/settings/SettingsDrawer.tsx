"use client";

import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/Button";
import { CloseIcon, RepeatIcon } from "@/components/ui/icons";
import { DetectorSettings } from "@/components/upload/DetectorSettings";
import type { DetectorSettings as Settings } from "@/hooks/useDetectorSettings";
import { formatPercent } from "@/lib/format";
import type { EquipmentModel } from "@/lib/types";

type SettingsDrawerProps = {
  open: boolean;
  onClose: () => void;
  settings: Settings;
  model: EquipmentModel | null;
  rerunFile: string | null;
  rerunDisabled: boolean;
  onRerun: () => void;
};

function ModelFacts({ model }: { model: EquipmentModel }) {
  const facts = [
    ["Model", model.base_model.replace(/\.pt$/, "")],
    ["Classes", String(model.classes.length)],
    ["Min. confidence", formatPercent(model.confidence)],
    ...(model.test_metrics?.mAP50 !== undefined ? [["Test mAP50", model.test_metrics.mAP50.toFixed(2)]] : []),
  ];
  return (
    <dl className="grid grid-cols-2 gap-x-4 gap-y-2.5">
      {facts.map(([label, value]) => (
        <div key={label}>
          <dt className="text-[12px] text-ink-mute">{label}</dt>
          <dd className="font-mono text-[13px]">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function SettingsDrawer({ open, onClose, settings, model, rerunFile, rerunDisabled, onRerun }: SettingsDrawerProps) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) element.showModal();
    if (!open && element.open) element.close();
  }, [open]);

  return (
    <dialog
      ref={dialog}
      aria-labelledby="settings-title"
      onClose={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
      className="fixed inset-y-0 right-0 left-auto m-0 h-dvh max-h-none w-[24rem] max-w-[calc(100vw-1.5rem)] border-0 border-l border-line bg-surface p-0 text-ink shadow-[-16px_0_40px_-12px_rgba(27,27,25,0.2)] open:animate-sheet-in"
    >
      <div className="flex h-full flex-col">
        <header className="flex items-center justify-between border-b border-line px-5 py-3.5">
          <h2 id="settings-title" className="text-[15px] font-semibold">
            Detector settings
          </h2>
          <Button variant="quiet" size="sm" onClick={onClose} aria-label="Close settings" className="-mr-2 px-2">
            <CloseIcon className="size-4" />
          </Button>
        </header>

        <div className="flex-1 space-y-7 overflow-y-auto px-5 py-5">
          <section>
            <h3 className="mb-3 text-[13px] font-semibold text-ink-soft">Hotspot detector</h3>
            <DetectorSettings settings={settings} />
          </section>

          {model && (
            <section className="border-t border-line pt-5">
              <h3 className="text-[13px] font-semibold text-ink-soft">Equipment model</h3>
              <p className="mt-1 mb-3 text-[12.5px] leading-relaxed text-ink-mute">
                Finds substation equipment in the camera&apos;s photo. Set on the server.
              </p>
              <ModelFacts model={model} />
            </section>
          )}
        </div>

        <footer className="border-t border-line px-5 py-4">
          {rerunFile ? (
            <Button variant="primary" className="w-full" disabled={rerunDisabled} onClick={onRerun}>
              <RepeatIcon className="size-4" />
              <span className="truncate">Run again on {rerunFile}</span>
            </Button>
          ) : (
            <p className="text-[12.5px] text-ink-mute">These settings apply to your next upload.</p>
          )}
        </footer>
      </div>
    </dialog>
  );
}
