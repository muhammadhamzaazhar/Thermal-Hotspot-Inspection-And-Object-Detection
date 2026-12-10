"use client";

import { useRef } from "react";
import { HistoryMenu } from "@/components/layout/HistoryMenu";
import { Button } from "@/components/ui/Button";
import { Mark, SlidersIcon, UploadIcon } from "@/components/ui/icons";
import type { BackendStatus, SessionItem } from "@/lib/types";

const statusCopy: Record<BackendStatus, { label: string; dot: string }> = {
  connecting: { label: "Connecting", dot: "bg-ink-mute animate-pulse" },
  online: { label: "Online", dot: "bg-moss" },
  offline: { label: "Offline", dot: "bg-major" },
};

type HeaderProps = {
  appName: string;
  status: BackendStatus;
  items: SessionItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
  detectorLabel: string | null;
  settingsModified: boolean;
  onOpenSettings: () => void;
  accept: string | undefined;
  uploadDisabled: boolean;
  onFile: (file: File) => void;
};

export function Header({
  appName,
  status,
  items,
  activeId,
  onSelect,
  detectorLabel,
  settingsModified,
  onOpenSettings,
  accept,
  uploadDisabled,
  onFile,
}: HeaderProps) {
  const input = useRef<HTMLInputElement>(null);
  const state = statusCopy[status];

  return (
    <header className="sticky top-0 z-20 border-b border-line bg-surface/90 backdrop-blur-sm">
      <div className="mx-auto flex h-14 max-w-[90rem] items-center gap-3 px-4 sm:gap-4 sm:px-6">
        <div className="flex items-center gap-2.5">
          <Mark className="size-7" />
          <span className="hidden text-[15px] font-semibold tracking-[-0.01em] md:inline">{appName}</span>
        </div>

        <HistoryMenu items={items} activeId={activeId} onSelect={onSelect} />

        <div className="ml-auto flex items-center gap-2 sm:gap-3">
          <span className="flex items-center gap-1.5 text-[12.5px] text-ink-mute" role="status" title={`Inspection service ${state.label.toLowerCase()}`}>
            <span className={`size-1.5 rounded-full ${state.dot}`} />
            <span className="hidden lg:inline">{state.label}</span>
          </span>

          {detectorLabel && (
            <Button variant="quiet" onClick={onOpenSettings} aria-label="Detector settings" className="relative">
              <SlidersIcon className="size-4" />
              <span className="hidden sm:inline">{detectorLabel}</span>
              {settingsModified && (
                <span className="absolute top-1.5 right-1.5 size-1.5 rounded-full bg-ember sm:static" title="Settings changed from the defaults" />
              )}
            </Button>
          )}

          <Button variant="primary" disabled={uploadDisabled} onClick={() => input.current?.click()} aria-label="New inspection">
            <UploadIcon className="size-4" />
            <span className="hidden sm:inline">New inspection</span>
          </Button>
          <input
            ref={input}
            type="file"
            accept={accept}
            className="sr-only"
            tabIndex={-1}
            aria-hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              if (file) onFile(file);
            }}
          />
        </div>
      </div>
    </header>
  );
}
