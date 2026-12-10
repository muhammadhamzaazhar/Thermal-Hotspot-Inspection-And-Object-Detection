import type { BackendConfig, PipelineEvent } from "@/lib/types";

const API_BASE = "/api";

async function readError(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") return body.detail;
  } catch {}
  return `Request failed with status ${response.status}.`;
}

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!response.ok) throw new Error(await readError(response));
  return response.json() as Promise<T>;
}

export function getConfig(): Promise<BackendConfig> {
  return getJson<BackendConfig>("/config");
}

export function getHealth(): Promise<{ status: string }> {
  return getJson<{ status: string }>("/health");
}

export async function streamInspection(
  file: File,
  detector: string,
  params: Record<string, number>,
  onEvent: (event: PipelineEvent) => void,
): Promise<void> {
  const body = new FormData();
  body.append("file", file);
  body.append("detector", detector);
  body.append("params", JSON.stringify(params));

  const response = await fetch(`${API_BASE}/inspect`, { method: "POST", body });
  if (!response.ok || !response.body) throw new Error(await readError(response));

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line.trim()) onEvent(JSON.parse(line) as PipelineEvent);
    }
  }
  if (buffer.trim()) onEvent(JSON.parse(buffer) as PipelineEvent);
}
