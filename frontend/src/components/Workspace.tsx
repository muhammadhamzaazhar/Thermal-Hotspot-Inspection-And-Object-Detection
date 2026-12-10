"use client";

import { useState } from "react";
import { EmptyState } from "@/components/EmptyState";
import { FailedView } from "@/components/FailedView";
import { Header } from "@/components/layout/Header";
import { RunningView } from "@/components/pipeline/RunningView";
import { ResultView } from "@/components/results/ResultView";
import { SettingsDrawer } from "@/components/settings/SettingsDrawer";
import { AlertIcon, CloseIcon } from "@/components/ui/icons";
import { useBackend } from "@/hooks/useBackend";
import { useDetectorSettings } from "@/hooks/useDetectorSettings";
import { useInspections } from "@/hooks/useInspections";
import { humanize } from "@/lib/format";
import { publicEnv } from "@/lib/public-env";
import { validateUpload } from "@/lib/upload";

function Alert({ message, onDismiss }: { message: string; onDismiss?: () => void }) {
  return (
    <div role="alert" className="mb-5 flex items-center gap-3 rounded-lg border border-major-edge bg-major-tint px-4 py-2.5 text-[13.5px] text-major">
      <AlertIcon className="size-4 shrink-0" />
      <span className="flex-1">{message}</span>
      {onDismiss && (
        <button type="button" onClick={onDismiss} aria-label="Dismiss" className="-mr-1 rounded p-1 hover:bg-major/10">
          <CloseIcon className="size-4" />
        </button>
      )}
    </div>
  );
}

export function Workspace() {
  const { config, status } = useBackend();
  const settings = useDetectorSettings(config);
  const session = useInspections();
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const active = session.active;
  const canUpload = status === "online" && Boolean(config && settings.detector) && settings.valid && !session.busy;
  const openSettings = () => setSettingsOpen(true);

  function start(file: File) {
    if (!config || !settings.detector) return;
    const problem = validateUpload(file, config.upload);
    setUploadError(problem);
    if (!problem) session.run(file, settings.detector.name, settings.params);
  }

  let content;
  if (active?.result && config) {
    content = <ResultView key={active.result.id} result={active.result} config={config} onOpenSettings={openSettings} />;
  } else if (active?.status === "running" && config) {
    content = <RunningView item={active} stages={config.stages} />;
  } else if (active?.status === "failed") {
    content = <FailedView item={active} rules={config?.upload ?? null} disabled={!canUpload} onFile={start} />;
  } else {
    content = <EmptyState config={config} status={status} disabled={!canUpload} onFile={start} />;
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Header
        appName={publicEnv.appName}
        status={status}
        items={session.items}
        activeId={active?.id ?? null}
        onSelect={session.select}
        detectorLabel={settings.detector ? `${humanize(settings.detector.name)} detector` : null}
        settingsModified={settings.modified}
        onOpenSettings={openSettings}
        accept={config?.upload.extensions.join(",")}
        uploadDisabled={!canUpload}
        onFile={start}
      />

      <main className="mx-auto w-full max-w-[90rem] flex-1 px-4 py-5 sm:px-6 sm:py-6">
        {uploadError && <Alert message={uploadError} onDismiss={() => setUploadError(null)} />}
        {status === "offline" && active && (
          <Alert message="The inspection service is unreachable. Uploads are paused until it responds." />
        )}
        {content}
      </main>

      <SettingsDrawer
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        settings={settings}
        model={config?.equipment ?? null}
        rerunFile={active && active.status !== "running" ? active.file.name : null}
        rerunDisabled={!canUpload}
        onRerun={() => {
          if (!active) return;
          setSettingsOpen(false);
          start(active.file);
        }}
      />
    </div>
  );
}
