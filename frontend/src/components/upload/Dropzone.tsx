"use client";

import { useState, type DragEvent } from "react";
import { UploadIcon } from "@/components/ui/icons";
import type { UploadRules } from "@/lib/types";

type DropzoneProps = {
  rules: UploadRules | null;
  disabled?: boolean;
  onFile: (file: File) => void;
};

export function Dropzone({ rules, disabled = false, onFile }: DropzoneProps) {
  const [dragging, setDragging] = useState(false);
  const accept = rules?.extensions.join(",");
  const hint = rules ? `${rules.extensions.join(", ").toUpperCase()} · up to ${rules.max_mb} MB` : "";

  function handleDrag(event: DragEvent<HTMLLabelElement>, over: boolean) {
    event.preventDefault();
    if (!disabled) setDragging(over);
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file && !disabled) onFile(file);
  }

  return (
    <label
      onDragEnter={(event) => handleDrag(event, true)}
      onDragOver={(event) => handleDrag(event, true)}
      onDragLeave={(event) => handleDrag(event, false)}
      onDrop={handleDrop}
      aria-disabled={disabled}
      className={`group flex min-h-[18rem] cursor-pointer flex-col items-center justify-center gap-4 rounded-xl border-[1.5px] border-dashed px-6 py-10 text-center transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ink aria-disabled:cursor-not-allowed aria-disabled:opacity-60 ${
        dragging ? "border-ember bg-ember-soft/50" : "border-line-strong bg-surface hover:border-ink-mute hover:bg-paper/50"
      }`}
    >
      <input
        type="file"
        accept={accept}
        disabled={disabled}
        className="sr-only"
        onChange={(event) => {
          const file = event.target.files?.[0];
          event.target.value = "";
          if (file) onFile(file);
        }}
      />
      <span className="flex size-12 items-center justify-center rounded-full bg-sunken text-ink-soft transition-colors group-hover:text-ink">
        <UploadIcon className="size-5" />
      </span>
      <span className="space-y-1.5">
        <span className="block text-[16px] font-medium text-ink">
          {dragging ? "Release to upload" : "Drop a radiometric JPG here"}
        </span>
        <span className="block text-[13.5px] text-ink-mute">
          or <span className="text-ink underline decoration-line-strong underline-offset-2">browse files</span>
        </span>
        {hint && <span className="block pt-1 font-mono text-[12px] tracking-wide text-ink-mute">{hint}</span>}
      </span>
    </label>
  );
}
