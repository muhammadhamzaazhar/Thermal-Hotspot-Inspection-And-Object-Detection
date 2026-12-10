"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { streamInspection } from "@/lib/client";
import type { PipelineEvent, SessionItem } from "@/lib/types";

function applyEvent(item: SessionItem, event: PipelineEvent): SessionItem {
  switch (event.type) {
    case "stage":
      return {
        ...item,
        stages: {
          ...item.stages,
          [event.stage]: { status: event.status, ms: event.ms, reason: event.reason },
        },
      };
    case "result":
      return { ...item, status: "done", result: event.data };
    case "error":
      return { ...item, status: "failed", error: event.message };
  }
}

function fail(item: SessionItem, message: string): SessionItem {
  return { ...item, status: "failed", error: message };
}

export function useInspections() {
  const [items, setItems] = useState<SessionItem[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const counter = useRef(0);
  const previews = useRef<string[]>([]);

  useEffect(() => {
    const urls = previews.current;
    return () => urls.forEach((url) => URL.revokeObjectURL(url));
  }, []);

  const update = useCallback((id: string, change: (item: SessionItem) => SessionItem) => {
    setItems((current) => current.map((item) => (item.id === id ? change(item) : item)));
  }, []);

  const run = useCallback(
    async (file: File, detector: string, params: Record<string, number>) => {
      counter.current += 1;
      const id = `${Date.now()}-${counter.current}`;
      const previewUrl = URL.createObjectURL(file);
      previews.current.push(previewUrl);

      setItems((current) => [
        {
          id,
          file,
          previewUrl,
          startedAt: Date.now(),
          detector,
          params,
          status: "running",
          stages: {},
          result: null,
          error: null,
        },
        ...current,
      ]);
      setActiveId(id);

      let settled = false;
      try {
        await streamInspection(file, detector, params, (event) => {
          if (event.type !== "stage") settled = true;
          update(id, (item) => applyEvent(item, event));
        });
        if (!settled) {
          update(id, (item) => fail(item, "The connection closed before the inspection finished."));
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : "The upload failed.";
        update(id, (item) => fail(item, message));
      }
    },
    [update],
  );

  const active = items.find((item) => item.id === activeId) ?? null;
  const busy = items.some((item) => item.status === "running");

  return { items, active, busy, select: setActiveId, run };
}
