import Image from "next/image";
import { Spinner } from "@/components/ui/icons";
import { formatClock, plural } from "@/lib/format";
import type { SessionItem } from "@/lib/types";

function describe(item: SessionItem): string {
  if (item.status === "running") return "Processing";
  if (item.status === "failed") return "Failed";
  return plural(item.result?.hotspots.length ?? 0, "hotspot");
}

type SessionListProps = {
  items: SessionItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
};

export function SessionList({ items, activeId, onSelect }: SessionListProps) {
  return (
    <ul className="space-y-0.5">
      {items.map((item) => {
        const active = item.id === activeId;
        return (
          <li key={item.id}>
            <button
              type="button"
              onClick={() => onSelect(item.id)}
              aria-current={active}
              className={`grid w-full grid-cols-[3.25rem_minmax(0,1fr)] items-center gap-3 rounded-md px-2 py-2 text-left transition-colors ${
                active ? "bg-sunken" : "hover:bg-paper"
              }`}
            >
              <span className="relative aspect-[4/3] overflow-hidden rounded-[4px] bg-stage">
                <Image src={item.previewUrl} alt="" fill unoptimized sizes="52px" className="object-cover" />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-[13px] font-medium">{item.file.name}</span>
                <span className="mt-0.5 flex items-center gap-1.5 text-[12px] text-ink-mute">
                  {item.status === "running" && <Spinner className="size-3" />}
                  <span className={item.status === "failed" ? "text-major" : ""}>{describe(item)}</span>
                  <span aria-hidden>·</span>
                  <span className="font-mono text-[11.5px]">{formatClock(item.startedAt)}</span>
                </span>
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
