import type { Severity } from "@/lib/types";
import { severityTone } from "@/components/ui/severity";

export function SeverityTag({ severity, label }: { severity: Severity; label: string }) {
  const tone = severityTone[severity];
  return (
    <span className={`inline-flex items-center gap-1.5 text-[12px] font-medium ${tone.text}`}>
      <span className={`size-2 rounded-[2px] ${tone.bar}`} />
      {label}
    </span>
  );
}
