"use client";

import { useState } from "react";
import { EquipmentList } from "@/components/results/EquipmentList";
import { HotspotList } from "@/components/results/HotspotList";
import { MetadataList } from "@/components/results/MetadataList";
import { Verdict } from "@/components/results/Verdict";
import { Viewer } from "@/components/viewer/Viewer";
import type { BackendConfig, Focus, InspectionResult } from "@/lib/types";

type ResultViewProps = {
  result: InspectionResult;
  config: BackendConfig;
  onOpenSettings: () => void;
};

export function ResultView({ result, config, onOpenSettings }: ResultViewProps) {
  const [focus, setFocus] = useState<Focus>(null);

  return (
    <div className="space-y-5">
      <Verdict result={result} bands={config.severity} detectors={config.detectors} onOpenSettings={onOpenSettings} />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(20rem,1fr)]">
        <Viewer result={result} focus={focus} onFocus={setFocus} />
        <div className="flex min-w-0 flex-col gap-5">
          <HotspotList result={result} bands={config.severity} focus={focus} onFocus={setFocus} />
          <EquipmentList result={result} model={config.equipment} focus={focus} onFocus={setFocus} />
          <MetadataList groups={result.metadata} />
        </div>
      </div>
    </div>
  );
}
