import { apiTimeoutMs, apiUrl } from "@/lib/env";

export async function backendFetch(path: string, init?: RequestInit): Promise<Response> {
  return fetch(`${apiUrl()}${path}`, {
    ...init,
    cache: "no-store",
    signal: AbortSignal.timeout(apiTimeoutMs()),
  });
}

export function relay(upstream: Response): Response {
  const headers = new Headers({
    "cache-control": "no-store, no-transform",
    "x-accel-buffering": "no",
  });
  const contentType = upstream.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  return new Response(upstream.body, { status: upstream.status, headers });
}

export function unreachable(): Response {
  return Response.json(
    { detail: "The inspection service is not reachable." },
    { status: 502 },
  );
}
