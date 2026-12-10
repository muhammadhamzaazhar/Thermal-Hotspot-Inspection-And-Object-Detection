import { Panel } from "@/components/ui/Panel";
import { ChevronDownIcon } from "@/components/ui/icons";
import type { MetadataGroup } from "@/lib/types";

export function MetadataList({ groups }: { groups: MetadataGroup[] }) {
  const visible = groups.filter((group) => group.items.length > 0);
  if (visible.length === 0) return null;

  return (
    <Panel title="Capture details" className="flex flex-1 flex-col">
      <div className="flex-1 divide-y divide-line overflow-hidden rounded-lg border border-line bg-surface">
        {visible.map((group) => (
          <details key={group.title} open={group.title === visible[0].title} className="group">
            <summary className="flex cursor-pointer list-none items-center justify-between px-3.5 py-2.5 text-[13px] font-medium text-ink-soft select-none hover:bg-paper hover:text-ink [&::-webkit-details-marker]:hidden">
              {group.title}
              <ChevronDownIcon className="size-4 text-ink-mute transition-transform group-open:rotate-180" />
            </summary>
            <dl className="space-y-1.5 px-3.5 pt-0.5 pb-3">
              {group.items.map((item) => (
                <div key={item.label} className="grid grid-cols-[minmax(0,1fr)_auto] gap-3 text-[13px]">
                  <dt className="text-ink-mute">{item.label}</dt>
                  <dd className="truncate text-right font-mono text-[12.5px] text-ink">{item.value}</dd>
                </div>
              ))}
            </dl>
          </details>
        ))}
      </div>
    </Panel>
  );
}
