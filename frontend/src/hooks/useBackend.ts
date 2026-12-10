"use client";

import { useEffect, useState } from "react";
import { getConfig, getHealth } from "@/lib/client";
import { publicEnv } from "@/lib/public-env";
import type { BackendConfig, BackendStatus } from "@/lib/types";

export function useBackend() {
  const [config, setConfig] = useState<BackendConfig | null>(null);
  const [status, setStatus] = useState<BackendStatus>("connecting");

  useEffect(() => {
    let active = true;
    let loaded = false;

    async function check() {
      try {
        if (loaded) {
          await getHealth();
        } else {
          const next = await getConfig();
          if (!active) return;
          loaded = true;
          setConfig(next);
        }
        if (active) setStatus("online");
      } catch {
        if (active) setStatus("offline");
      }
    }

    check();
    const timer = setInterval(check, publicEnv.healthPollMs);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return { config, status };
}
