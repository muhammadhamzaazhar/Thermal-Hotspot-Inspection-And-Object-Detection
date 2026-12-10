import Image from "next/image";
import { StageList } from "@/components/pipeline/StageList";
import { Spinner } from "@/components/ui/icons";
import type { SessionItem, StageSpec } from "@/lib/types";

type RunningViewProps = { item: SessionItem; stages: StageSpec[] };

export function RunningView({ item, stages }: RunningViewProps) {
  const current = stages.find((stage) => item.stages[stage.id]?.status === "running");
  const finished = stages.filter((stage) => {
    const status = item.stages[stage.id]?.status;
    return status === "done" || status === "skipped";
  }).length;

  return (
    <div className="space-y-5" aria-busy="true">
      <section className="rounded-xl border border-line bg-surface px-4 py-3.5 sm:px-5">
        <div className="flex items-center gap-3">
          <Spinner className="size-5 shrink-0 text-ember" />
          <div className="min-w-0 flex-1">
            <h1 className="text-[16px] font-semibold tracking-[-0.01em]">{current?.label ?? "Uploading"}…</h1>
            <p className="truncate font-mono text-[12.5px] text-ink-mute">{item.file.name}</p>
          </div>
          <span className="font-mono text-[12.5px] tabular-nums text-ink-mute">
            {finished} / {stages.length}
          </span>
        </div>
        <div className="mt-3 grid gap-1" style={{ gridTemplateColumns: `repeat(${stages.length}, minmax(0, 1fr))` }}>
          {stages.map((stage) => {
            const status = item.stages[stage.id]?.status;
            const tone =
              status === "done"
                ? "bg-ink"
                : status === "skipped"
                  ? "bg-ink-mute"
                  : status === "running"
                    ? "bg-ember animate-pulse"
                    : "bg-sunken";
            return <span key={stage.id} className={`h-1 rounded-full ${tone}`} />;
          })}
        </div>
      </section>

      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(20rem,1fr)]">
        <section className="overflow-hidden rounded-xl border border-line bg-sunken p-3 sm:p-4">
          <div className="relative mx-auto aspect-[4/3] w-full max-w-2xl overflow-hidden rounded-[3px] bg-stage">
            <Image src={item.previewUrl} alt="" fill unoptimized sizes="672px" className="object-contain opacity-40 grayscale" />
            <div className="absolute inset-0 overflow-hidden">
              <div className="animate-sweep h-full w-1/3 bg-gradient-to-r from-transparent via-white/15 to-transparent" />
            </div>
          </div>
        </section>
        <section>
          <h2 className="mb-2 px-0.5 text-[13px] font-semibold text-ink-soft">Pipeline</h2>
          <div className="rounded-lg border border-line bg-surface px-3.5 py-2">
            <StageList stages={stages} states={item.stages} />
          </div>
        </section>
      </div>
    </div>
  );
}
