"use client";

import { useRef, useState } from "react";
import { SessionList } from "@/components/session/SessionList";
import { ChevronDownIcon, HistoryIcon } from "@/components/ui/icons";
import { useDismiss } from "@/hooks/useDismiss";
import { plural } from "@/lib/format";
import type { SessionItem } from "@/lib/types";

type HistoryMenuProps = {
  items: SessionItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
};

export function HistoryMenu({ items, activeId, onSelect }: HistoryMenuProps) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  useDismiss(root, open, () => setOpen(false));

  if (items.length === 0) return null;

  return (
    <div ref={root} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="true"
        onClick={() => setOpen((value) => !value)}
        className={`flex h-9 items-center gap-2 rounded-md border px-2.5 text-[13px] transition-colors ${
          open ? "border-ink-mute bg-surface text-ink" : "border-line-strong bg-surface text-ink-soft hover:text-ink"
        }`}
      >
        <HistoryIcon className="size-4" />
        <span className="hidden sm:inline">{plural(items.length, "inspection")}</span>
        <span className="font-mono text-[12px] sm:hidden">{items.length}</span>
        <ChevronDownIcon className={`size-3.5 transition-transform ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div className="absolute top-full left-0 z-30 mt-1.5 w-[20rem] max-w-[calc(100vw-2rem)] rounded-lg border border-line bg-surface p-1.5 shadow-[0_12px_32px_-8px_rgba(27,27,25,0.18),0_2px_6px_rgba(27,27,25,0.06)]">
          <p className="px-2 pt-1 pb-1.5 text-[12px] text-ink-mute">This session</p>
          <div className="max-h-[60vh] overflow-y-auto">
            <SessionList
              items={items}
              activeId={activeId}
              onSelect={(id) => {
                onSelect(id);
                setOpen(false);
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
