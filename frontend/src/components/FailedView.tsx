import { AlertIcon } from "@/components/ui/icons";
import { Dropzone } from "@/components/upload/Dropzone";
import type { SessionItem, UploadRules } from "@/lib/types";

type FailedViewProps = {
  item: SessionItem;
  rules: UploadRules | null;
  disabled: boolean;
  onFile: (file: File) => void;
};

export function FailedView({ item, rules, disabled, onFile }: FailedViewProps) {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-6 pt-4 sm:pt-10">
      <section className="flex items-start gap-3 rounded-xl border border-major-edge bg-major-tint px-4 py-3.5 sm:px-5">
        <AlertIcon className="mt-0.5 size-5 shrink-0 text-major" />
        <div className="min-w-0">
          <h1 className="text-[16px] font-semibold tracking-[-0.01em] text-major">Couldn&apos;t inspect this file</h1>
          <p className="mt-0.5 text-[13.5px] leading-relaxed text-ink-soft">{item.error}</p>
          <p className="mt-1 truncate font-mono text-[12.5px] text-ink-mute">{item.file.name}</p>
        </div>
      </section>
      <Dropzone rules={rules} disabled={disabled} onFile={onFile} />
    </div>
  );
}
