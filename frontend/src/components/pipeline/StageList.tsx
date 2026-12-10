import { CheckIcon, CrossIcon, Spinner } from "@/components/ui/icons";
import { formatMs } from "@/lib/format";
import type { StageSpec, StageState, StageStatus } from "@/lib/types";

function StatusMark({ status }: { status: StageStatus }) {
  switch (status) {
    case "running":
      return <Spinner className="size-[18px] text-ember" />;
    case "done":
      return (
        <span className="flex size-[18px] items-center justify-center rounded-full bg-ink text-surface">
          <CheckIcon className="size-3" />
        </span>
      );
    case "failed":
      return (
        <span className="flex size-[18px] items-center justify-center rounded-full bg-major text-surface">
          <CrossIcon className="size-3" />
        </span>
      );
    case "skipped":
      return (
        <span className="flex size-[18px] items-center justify-center">
          <span className="h-px w-3 bg-ink-mute" />
        </span>
      );
    default:
      return <span className="size-[18px] rounded-full border-[1.5px] border-line-strong" />;
  }
}

type StageListProps = {
  stages: StageSpec[];
  states: Record<string, StageState> | null;
};

export function StageList({ stages, states }: StageListProps) {
  return (
    <ol className="space-y-1">
      {stages.map((stage) => {
        const state = states?.[stage.id] ?? { status: "pending" as const };
        const muted = state.status === "pending" || state.status === "skipped";
        return (
          <li
            key={stage.id}
            title={state.reason}
            className="grid grid-cols-[18px_minmax(0,1fr)_auto] items-center gap-3 py-1.5"
          >
            <StatusMark status={state.status} />
            <span
              className={`truncate text-[13.5px] ${muted ? "text-ink-mute" : "text-ink"} ${state.status === "running" ? "font-medium" : ""}`}
            >
              {stage.label}
            </span>
            <span className="font-mono text-[12px] tabular-nums text-ink-mute">
              {state.status === "done" && formatMs(state.ms)}
              {state.status === "skipped" && "skipped"}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
