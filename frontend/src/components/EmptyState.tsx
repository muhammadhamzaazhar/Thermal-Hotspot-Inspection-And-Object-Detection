import { Dropzone } from "@/components/upload/Dropzone";
import type { BackendConfig, BackendStatus } from "@/lib/types";

type EmptyStateProps = {
  config: BackendConfig | null;
  status: BackendStatus;
  disabled: boolean;
  onFile: (file: File) => void;
};

export function EmptyState({ config, status, disabled, onFile }: EmptyStateProps) {
  return (
    <section className="mx-auto w-full max-w-3xl pt-4 sm:pt-10">
      <h1 className="text-[24px] font-semibold tracking-[-0.02em]">Inspect a thermogram</h1>
      <p className="mt-2 max-w-2xl text-[14.5px] leading-relaxed text-ink-soft">
        Upload a radiometric JPG from a FLIR camera. Temperatures come from the data embedded in the file, not from
        the picture, and are mapped onto the photo the camera took alongside it.
      </p>

      {status === "offline" && (
        <p className="mt-5 rounded-lg border border-major-edge bg-major-tint px-4 py-3 text-[13.5px] text-major">
          The inspection service is unreachable. Uploads are paused until it responds.
        </p>
      )}

      <div className="mt-6">
        <Dropzone rules={config?.upload ?? null} disabled={disabled} onFile={onFile} />
      </div>

      {config && (
        <ol className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-[13px] text-ink-soft">
          {config.stages.map((stage, index) => (
            <li key={stage.id} className="flex items-center gap-2">
              <span className="flex size-5 items-center justify-center rounded-full bg-sunken font-mono text-[11.5px] text-ink-mute">
                {index + 1}
              </span>
              {stage.label}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
